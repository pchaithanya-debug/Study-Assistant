import os
import re

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.security import secure_filename
from ..models import Document, DocumentChunk, User
from ..rag.processor import (
    allowed_file, extract_text, clean_text, chunk_text,
)
from ..rag.retriever import index_document_chunks, retrieve
from ..rag.vector_store import get_vector_store
from ..ai import get_ai_provider
from ..ai.prompts.summary import summary_prompt
from ..ai.rule_provider import generate_summary_from_text
from .gamification_service import check_and_unlock, notify


class DocumentError(Exception):
    pass


def save_upload(user: User, filename: str, content: bytes) -> Document:
    ext = os.path.splitext(filename)[1].lower()
    if not allowed_file(filename):
        raise DocumentError("Unsupported file type. Allowed: .pdf, .txt, .docx")
    if len(content) > settings.max_upload_bytes:
        raise DocumentError(
            f"File too large (max {settings.MAX_UPLOAD_SIZE_MB}MB)"
        )
    if not content:
        raise DocumentError("File is empty")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = secure_filename(filename)
    path = os.path.join(settings.UPLOAD_DIR, safe_name)
    with open(path, "wb") as f:
        f.write(content)

    doc = Document(
        user_id=user.id,
        filename=safe_name,
        original_name=filename,
        file_type=ext.lstrip("."),
        size_bytes=len(content),
        status="processing",
    )
    return doc, path


def process_document(db: Session, user: User, doc: Document, path: str,
                     subject_id: int | None = None, topic_id: int | None = None):
    """Extract, chunk, embed and index a document. Updates status."""
    try:
        with open(path, "rb") as f:
            content = f.read()
        text, page_count = extract_text(doc.filename, content, doc.file_type)
        text = clean_text(text)
        if not text:
            raise DocumentError("No readable text extracted from this file.")
        doc.page_count = page_count
        doc.subject_id = subject_id
        doc.topic_id = topic_id

        chunks = chunk_text(text)
        db.flush()
        chunk_records = []
        for i, chunk_text_val in enumerate(chunks):
            cr = DocumentChunk(
                user_id=user.id,
                document_id=doc.id,
                subject_id=subject_id,
                topic_id=topic_id,
                page_number=_estimate_page(i, page_count, len(chunks)),
                chunk_index=i,
                text=chunk_text_val,
            )
            db.add(cr)
            chunk_records.append(cr)
        db.commit()
        for cr in chunk_records:
            db.refresh(cr)

        indexed = index_document_chunks(db, chunk_records)
        doc.status = "ready"
        db.add(doc)
        db.commit()
        check_and_unlock(db, user)
        db.commit()
        return doc, len(chunks), indexed
    except DocumentError:
        doc.status = "failed"
        doc.error = "No readable text found."
        db.add(doc)
        db.commit()
        raise
    except Exception as exc:
        doc.status = "failed"
        doc.error = str(exc)[:300]
        db.add(doc)
        db.commit()
        raise DocumentError("Failed to process document: " + str(exc))


def _estimate_page(index: int, page_count: int, total_chunks: int) -> int:
    if page_count <= 0 or total_chunks <= 0:
        return 1
    return max(1, min(page_count, (index * page_count) // total_chunks + 1))


def get_user_document(db: Session, user: User, doc_id: int) -> Document | None:
    return db.query(Document).filter(
        Document.id == doc_id, Document.user_id == user.id
    ).first()


def delete_document(db: Session, user: User, doc_id: int):
    doc = get_user_document(db, user, doc_id)
    if not doc:
        raise DocumentError("Document not found")
    path = os.path.join(settings.UPLOAD_DIR, doc.filename)
    if os.path.exists(path):
        os.remove(path)
    get_vector_store().delete_document(doc.id)
    db.delete(doc)
    db.commit()


def document_text(db: Session, doc: Document, limit: int = 12000) -> str:
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.chunk_index.asc())
        .all()
    )
    return "\n\n".join(c.text for c in chunks)[:limit]


def ask_document(db: Session, user: User, doc: Document, question: str):
    hits = retrieve(db, user.id, question, k=6, document_id=doc.id)
    context = "\n\n".join(
        f"[{i}] (page {c['page_number']}) {c['text'][:700]}" for i, (c, _) in enumerate(hits, 1)
    )
    system = (
        "You are an assistant that answers questions strictly from the provided document excerpts. "
        "If the answer is not in the excerpts, say 'I could not find this in the document.' "
        "Cite the page number when you use a source: (Source: filename, page N)."
    )
    from ..models import Document
    filename = doc.original_name
    user_prompt = f"DOCUMENT EXCERPTS:\n{context}\n\nQUESTION: {question}"

    provider = get_ai_provider()
    answer = ""
    try:
        answer = provider.chat(system, user_prompt, max_tokens=800)
    except Exception:
        answer = (
            "I could not reach the AI provider. Based on the document, here is a relevant excerpt:\n\n"
            + (hits[0][0]["text"][:600] if hits else "No excerpts available.")
        )

    sources = [
        {
            "document_id": doc.id,
            "filename": doc.original_name,
            "page_number": c["page_number"],
            "snippet": c["text"][:300],
        }
        for c, _ in hits[:3]
    ]
    return answer, sources


def generate_summary(db: Session, user: User, doc: Document, style: str = "quick") -> dict:
    text = document_text(db, doc)
    if not text:
        raise DocumentError("No extractable text in this document.")
    provider = get_ai_provider()
    summary_text = ""
    key_concepts = []
    try:
        system, user_prompt = summary_prompt(text, style)
        data = provider.generate_json(system, user_prompt, "summary")
        if data:
            summary_text = str(data.get("summary", ""))
            key_concepts = data.get("key_concepts") or []
        if not summary_text:
            summary_text = provider.chat(system, user_prompt, max_tokens=1000)
    except Exception:
        pass
    if not summary_text:
        summary_text = generate_summary_from_text(text, style)
        if not key_concepts:
            kws = re.findall(r"[A-Za-z][A-Za-z\-]{4,}", text.lower())
            from collections import Counter
            stop = {"which", "their", "there", "about", "because", "being", "process", "system", "example", "following"}
            common = Counter(w for w in kws if w not in stop).most_common(10)
            key_concepts = [w for w, _ in common]
    doc.summary = summary_text
    if key_concepts:
        doc.key_concepts = key_concepts
    db.add(doc)
    db.commit()
    return {"summary": summary_text, "key_concepts": key_concepts}
