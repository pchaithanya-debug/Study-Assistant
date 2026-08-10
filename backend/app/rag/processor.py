"""Document text extraction (PDF/TXT/DOCX), cleaning and chunking."""
import io
import re
from typing import Optional

import fitz  # PyMuPDF
import docx


ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}

CHUNK_SIZE = 900
CHUNK_OVERLAP = 120


def allowed_file(filename: str) -> bool:
    import os
    return os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS


def extract_text(filename: str, content: bytes, file_type: str) -> tuple[str, int]:
    """Return (clean_text, page_count)."""
    file_type = file_type.lower().lstrip(".")
    if file_type == "pdf":
        return _extract_pdf(content)
    if file_type == "docx":
        return _extract_docx(content)
    return _extract_txt(content)


def _extract_pdf(content: bytes) -> tuple[str, int]:
    text_parts = []
    page_count = 0
    doc = fitz.open(stream=content, filetype="pdf")
    page_count = doc.page_count
    for page in doc:
        text_parts.append(page.get_text())
    doc.close()
    return "\n".join(text_parts), page_count


def _extract_docx(content: bytes) -> tuple[str, int]:
    buf = io.BytesIO(content)
    doc = docx.Document(buf)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            paragraphs.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(paragraphs), 0


def _extract_txt(content: bytes) -> tuple[str, int]:
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("latin-1", errors="ignore")
    return text, 0


def clean_text(text: str) -> str:
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = clean_text(text)
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(current)
            # split very long paragraphs
            while len(para) > chunk_size:
                chunks.append(para[:chunk_size])
                para = para[chunk_size - overlap:]
            current = para
    if current:
        chunks.append(current)
    return chunks
