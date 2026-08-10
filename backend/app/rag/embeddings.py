"""Embedding provider with graceful fallback so the app works fully offline."""
import math
import hashlib
import re

from ..core.config import settings

try:
    from sentence_transformers import SentenceTransformer

    _model = None


    def _load_model():
        global _model
        if _model is None:
            _model = SentenceTransformer(settings.EMBEDDING_MODEL)
        return _model

    def _sbert_embed(texts: list[str]) -> list[list[float]]:
        m = _load_model()
        return m.encode(texts, normalize_embeddings=True).tolist()

    SBERT_AVAILABLE = True
except Exception:
    _sbert_embed = None
    SBERT_AVAILABLE = False


def _hash_embed(text: str, dim: int = 256) -> list[float]:
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    for tok in tokens:
        h = hashlib.md5(tok.encode()).digest()
        idx = int.from_bytes(h[:4], "big") % dim
        sign = 1.0 if (h[4] & 1) else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def embed_texts(texts: list[str]) -> list[list[float]]:
    if SBERT_AVAILABLE:
        try:
            return _sbert_embed(texts)
        except Exception:
            pass
    return [_hash_embed(t) for t in texts]


def embeddings_available() -> bool:
    return SBERT_AVAILABLE
