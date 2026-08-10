"""RAG retriever: user-scoped similarity search over the vector store."""
from typing import Optional
from sqlalchemy.orm import Session

from .embeddings import embed_texts
from .vector_store import get_vector_store
from ..models import DocumentChunk


def retrieve(
    db: Session,
    user_id: int,
    query: str,
    k: int = 6,
    document_id: Optional[int] = None,
    topic_id: Optional[int] = None,
) -> list[tuple[dict, float]]:
    """Retrieve relevant chunks, always filtered by user_id.

    Returns list of (chunk_dict, score) where chunk_dict has metadata + text.
    """
    embedding = embed_texts([query])[0]
    store = get_vector_store()
    results = store.search(
        embedding, user_id=user_id, k=k,
        document_id=document_id, topic_id=topic_id,
    )
    out = []
    for rec, score in results:
        out.append(
            (
                {
                    "document_id": rec.document_id,
                    "page_number": rec.page_number,
                    "text": rec.text,
                    "subject_id": rec.subject_id,
                    "topic_id": rec.topic_id,
                },
                score,
            )
        )
    return out


def retrieve_context(
    db: Session, user_id: int, query: str, k: int = 6,
    document_id: Optional[int] = None, topic_id: Optional[int] = None,
) -> str:
    hits = retrieve(db, user_id, query, k, document_id, topic_id)
    if not hits:
        return ""
    lines = []
    for i, (chunk, score) in enumerate(hits, 1):
        lines.append(f"[{i}] (page {chunk['page_number']}) {chunk['text'][:600]}")
    return "\n\n".join(lines)


def index_document_chunks(db: Session, chunks: list[DocumentChunk]):
    """Embed + store all chunks of a document in the vector store."""
    from .vector_store import get_vector_store, ChunkRecord, new_chunk_id

    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)
    store = get_vector_store()
    records = []
    for c, emb in zip(chunks, embeddings):
        records.append(
            ChunkRecord(
                id=f"d{c.document_id}_c{c.chunk_index}",
                user_id=c.user_id,
                document_id=c.document_id,
                subject_id=c.subject_id,
                topic_id=c.topic_id,
                page_number=c.page_number,
                chunk_index=c.chunk_index,
                text=c.text,
                embedding=emb,
            )
        )
    store.upsert(records)
    return len(records)
