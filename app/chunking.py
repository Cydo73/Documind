def chunk_sections(sections: list[dict], size: int, overlap: int) -> list[dict]:
    if overlap >= size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []
    for section in sections:
        text = section["text"]
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                # Prefer to cut at a paragraph or line break
                cut = max(text.rfind("\n\n", start, end), text.rfind("\n", start, end))
                if cut > start + size // 2:
                    end = cut
            piece = text[start:end].strip()
            if piece:
                chunks.append({**section, "text": piece, "chunk_index": len(chunks)})
            if end == len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks