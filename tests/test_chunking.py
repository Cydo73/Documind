from app.chunking import chunk_sections


def test_long_text_is_split():
    sections = [{"text": "word " * 600, "heading": "A", "page": None}]
    chunks = chunk_sections(sections, size=500, overlap=50)
    assert len(chunks) > 1
    assert all(len(c["text"]) <= 500 for c in chunks)
    assert all(c["heading"] == "A" for c in chunks)


def test_empty_input():
    assert chunk_sections([], size=500, overlap=50) == []