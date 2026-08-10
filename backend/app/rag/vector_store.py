"""Vector store: ChromaDB when available, in-memory cosine store otherwise.

The in-memory store keeps embeddings only in process memory (never persisted),
so switching DBs or restarts require re-indexing. Documents store text in the
relational DB, so chunks can always be re-embedded.
"""
import math
import uuid
from dataclasses import dataclass, field
from typing import Optional

from ..core.config import settings

try:
    import chromadb

    CHROMA_AVAILABLE = True
except Exception:
    CHROMA_AVAILABLE = False


@dataclass
class ChunkRecord:
    id: str
    user_id: int
    document_id: int
    subject_id: Optional[int]
    topic_id: Optional[int]
    page_number: int
    chunk_index: int
    text: str
    embedding: list[float] = field(default_factory=list)


class InMemoryStore:
    def __init__(self):
        self._chunks: dict[str, ChunkRecord] = {}

    def upsert(self, records: list[ChunkRecord]):
        for r in records:
            self._chunks[r.id] = r

    def delete_document(self, document_id: int):
        self._chunks = {
            k: v for k, v in self._chunks.items() if v.document_id != document_id
        }

    def search(self, query_embedding: list[float], user_id: int, k: int,
               document_id: Optional[int] = None, topic_id: Optional[int] = None) -> list[tuple[ChunkRecord, float]]:
        scored: list[tuple[ChunkRecord, float]] = []
        for rec in self._chunks.values():
            if rec.user_id != user_id:
                continue
            if document_id is not None and rec.document_id != document_id:
                continue
            if topic_id is not None and rec.topic_id != topic_id:
                continue
            if not rec.embedding:
                continue
            score = _cosine(query_embedding, rec.embedding)
            scored.append((rec, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:k]

    def count_for_user(self, user_id: int) -> int:
        return sum(1 for r in self._chunks.values() if r.user_id == user_id)


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)


class VectorStore:
    """Facade. Uses ChromaDB if configured+available, else in-memory."""

    def __init__(self):
        self._memory = InMemoryStore()
        self._chroma = None
        self._collection = None
        self._init_chroma()

    def _init_chroma(self):
        if not CHROMA_AVAILABLE:
            return
        if settings.VECTOR_STORE not in ("chroma", "auto"):
            return
        try:
            self._chroma = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIRECTORY)
            self._collection = self._chroma.get_or_create_collection("study_chunks", metadata={"hnsw:space": "cosine"})
        except Exception:
            self._chroma = None

    @property
    def mode(self) -> str:
        return "chroma" if self._collection is not None else "memory"

    def upsert(self, records: list[ChunkRecord]):
        self._memory.upsert(records)
        if self._collection is None:
            return
        ids = [r.id for r in records]
        embeddings = [r.embedding for r in records]
        metadatas = [
            {
                "user_id": r.user_id,
                "document_id": r.document_id,
                "subject_id": r.subject_id,
                "topic_id": r.topic_id,
                "page_number": r.page_number,
            }
            for r in records
        ]
        documents = [r.text for r in records]
        try:
            self._collection.upsert(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=documents)
        except Exception:
            pass

    def delete_document(self, document_id: int):
        self._memory.delete_document(document_id)
        if self._collection is not None:
            try:
                self._collection.delete(where={"document_id": document_id})
            except Exception:
                pass

    def search(self, query_embedding: list[float], user_id: int, k: int = 6,
               document_id: Optional[int] = None, topic_id: Optional[int] = None) -> list[tuple[ChunkRecord, float]]:
        if self._collection is not None:
            try:
                where = {"user_id": user_id}
                if document_id is not None:
                    where["document_id"] = document_id
                if topic_id is not None:
                    where["topic_id"] = topic_id
                res = self._collection.query(
                    query_embeddings=[query_embedding],
                    n_results=min(k * 3, 50),
                    where=where,
                )
                ids = (res.get("ids") or [[]])[0]
                distances = (res.get("distances") or [[]])[0]
                docs = (res.get("documents") or [[]])[0]
                metas = (res.get("metadatas") or [[]])[0]
                results = []
                for i, cid in enumerate(ids):
                    meta = metas[i] if i < len(metas) else {}
                    text = docs[i] if i < len(docs) else ""
                    score = 1.0 - distances[i] if i < len(distances) else 0.0
                    rec = ChunkRecord(
                        id=cid,
                        user_id=int(meta.get("user_id", user_id)),
                        document_id=int(meta.get("document_id", 0)),
                        subject_id=meta.get("subject_id"),
                        topic_id=meta.get("topic_id"),
                        page_number=int(meta.get("page_number", 1)),
                        chunk_index=0,
                        text=text,
                    )
                    results.append((rec, max(0.0, min(1.0, score))))
                return results[:k]
            except Exception:
                pass
        return self._memory.search(query_embedding, user_id, k, document_id, topic_id)


_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store


def reset_vector_store():
    global _store
    _store = None


def new_chunk_id() -> str:
    return str(uuid.uuid4())
