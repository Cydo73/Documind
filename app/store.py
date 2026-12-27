import uuid

from fastembed.rerank.cross_encoder import TextCrossEncoder
from functools import lru_cache
from threading import Lock

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

from app.config import settings

COLLECTION = "documind"
lock = Lock()


@lru_cache
def embedder():
    return TextEmbedding(model_name=settings.embedding_model)
@lru_cache
def reranker():
    return TextCrossEncoder(model_name=settings.rerank_model)


@lru_cache
def client():
    db = QdrantClient(path=settings.qdrant_path)
    if not db.collection_exists(COLLECTION):
        db.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(
                size=settings.vector_size, distance=models.Distance.COSINE
            ),
        )
    return db


def matching(document_id: str):
    return models.Filter(
        must=[
            models.FieldCondition(
                key="document_id", match=models.MatchValue(value=document_id)
            )
        ]
    )


def delete_document(document_id: str):
    with lock:
        client().delete(COLLECTION, points_selector=models.FilterSelector(filter=matching(document_id)))


def add_document(document_id: str, filename: str, chunks: list[dict]):
    vectors = list(embedder().passage_embed([c["text"] for c in chunks]))
    points = [
        models.PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{document_id}:{c['chunk_index']}")),
            vector=v.tolist(),
            payload={**c, "document_id": document_id, "filename": filename},
        )
        for c, v in zip(chunks, vectors)
    ]
    delete_document(document_id)
    with lock:
        client().upsert(COLLECTION, points=points)


def search(question: str, limit: int) -> list[dict]:
    vector = next(iter(embedder().query_embed(question))).tolist()
    fetch = max(limit, settings.rerank_candidates) if settings.rerank else limit
    with lock:
        result = client().query_points(COLLECTION, query=vector, limit=fetch, with_payload=True)
    hits = [{**p.payload, "score": p.score} for p in result.points]

    if settings.rerank and hits:
        scores = reranker().rerank(question, [h["text"] for h in hits])
        for hit, score in zip(hits, scores):
            hit["rerank_score"] = float(score)
        hits.sort(key=lambda h: h["rerank_score"], reverse=True)

    return hits[:limit]


def list_documents() -> list[dict]:
    documents, offset = {}, None
    with lock:
        while True:
            points, offset = client().scroll(COLLECTION, limit=200, offset=offset, with_payload=True)
            for p in points:
                key = p.payload["document_id"]
                entry = documents.setdefault(
                    key, {"document_id": key, "filename": p.payload["filename"], "chunks": 0}
                )
                entry["chunks"] += 1
            if offset is None:
                return list(documents.values())