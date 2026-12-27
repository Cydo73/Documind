import hashlib
import logging

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app import store
from app.chunking import chunk_sections
from app.config import settings
from app.extraction import extract
from app.generation import NOT_FOUND, generate_answer

app = FastAPI(title="DocuMind")
log = logging.getLogger("documind")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=1000)


def relevant_passages(question: str) -> list[dict]:
    hits = store.search(question, settings.top_k)
    return [h for h in hits if h["score"] >= settings.min_score]


@app.get("/")
def root():
    return {"message": "Welcome to DocuMind"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents", status_code=201)
def upload(file: UploadFile):
    limit = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "File is too large")
    try:
        sections = extract(file.filename, data)
    except ValueError as error:
        raise HTTPException(415, str(error))
    except Exception:
        log.exception("Extraction failed")
        raise HTTPException(422, "Could not read this file")

    chunks = chunk_sections(sections, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise HTTPException(422, "No usable text was found")

    document_id = hashlib.sha256(data).hexdigest()[:16]
    store.add_document(document_id, file.filename, chunks)
    return {"document_id": document_id, "filename": file.filename, "chunks": len(chunks)}


@app.get("/documents")
def documents():
    return store.list_documents()


@app.get("/documents/{document_id}")
def document(document_id: str):
    for item in store.list_documents():
        if item["document_id"] == document_id:
            return item
    raise HTTPException(404, "Document not found")


@app.delete("/documents/{document_id}", status_code=204)
def delete(document_id: str):
    store.delete_document(document_id)


@app.post("/search")
def search(body: Question):
    return {"results": store.search(body.question, settings.top_k)}


@app.post("/query")
def query(body: Question):
    passages = relevant_passages(body.question)
    if not passages:
        return {"answer": NOT_FOUND, "sources": []}
    try:
        answer = generate_answer(body.question, passages)
    except Exception:
        log.exception("Gemini request failed")
        raise HTTPException(502, "The answer service failed. Try again shortly.")
    sources = [
        {
            "number": i,
            "filename": p["filename"],
            "heading": p["heading"],
            "page": p["page"],
            "chunk": p["chunk_index"],
            "passage": p["text"],
        }
        for i, p in enumerate(passages, start=1)
    ]
    return {"answer": answer, "sources": sources}