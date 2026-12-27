from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup

ALLOWED = {".md", ".pdf", ".html", ".htm"}


def split_by_heading(text: str) -> list[dict]:
    sections, lines = [], []
    heading, in_code = None, False

    def save():
        body = "\n".join(lines).strip()
        if body:
            sections.append({"text": body, "heading": heading, "page": None})

    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        if line.startswith("#") and not in_code:
            save()
            lines.clear()
            heading = line.lstrip("#").strip()
        lines.append(line)
    save()
    return sections


def extract(filename: str, data: bytes) -> list[dict]:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED:
        raise ValueError(f"Unsupported file type: {suffix}")

    if suffix == ".pdf":
        if not data.startswith(b"%PDF"):
            raise ValueError("This file is not a real PDF")
        sections = []
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            for number, page in enumerate(pdf, start=1):
                text = page.get_text().strip()
                if text:
                    sections.append({"text": text, "heading": None, "page": number})
        return sections

    text = data.decode("utf-8", errors="replace")
    if suffix in {".html", ".htm"}:
        soup = BeautifulSoup(text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        for tag in soup.find_all(["h1", "h2", "h3"]):
            tag.insert_before("\n# ")
            tag.insert_after("\n")
        text = soup.get_text()
    return split_by_heading(text)