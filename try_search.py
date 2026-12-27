from app.chunking import chunk_sections
from app.extraction import extract
from app.store import add_document, search

data = open("data/sample.md", "rb").read()
add_document("sample", "sample.md", chunk_sections(extract("sample.md", data), 1200, 200))

for hit in search("How long before a request gives up?", 3):
    print(round(hit["score"], 3), hit["heading"])