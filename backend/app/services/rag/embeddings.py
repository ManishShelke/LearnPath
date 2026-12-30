"""Portable embedding service with sentence-transformers upgrade and deterministic 384-d fallback."""

from __future__ import annotations

import logging
import re
from typing import List, Optional

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer

from app.core.config import settings

logger = logging.getLogger(__name__)
EMBEDDING_DIM = 384

_st_model = None
_st_checked = False


def _load_sentence_transformers():
    global _st_model, _st_checked
    if _st_checked:
        return _st_model
    _st_checked = True
    if settings.EMBEDDING_PROVIDER == "tfidf":
        return None
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore

        _st_model = SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
        logger.info("Loaded local sentence-transformers model: %s", settings.EMBEDDING_MODEL)
    except Exception:
        _st_model = None
    return _st_model


_word_vectorizer = HashingVectorizer(
    n_features=EMBEDDING_DIM,
    alternate_sign=False,
    ngram_range=(1, 2),
    norm=None,
    lowercase=True,
    token_pattern=r"(?u)\b[A-Za-z0-9_+#.-]{2,}\b",
)

_char_vectorizer = HashingVectorizer(
    n_features=EMBEDDING_DIM,
    analyzer="char_wb",
    ngram_range=(3, 5),
    alternate_sign=False,
    norm=None,
    lowercase=True,
)


def _fallback_embed_batch(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    cleaned = [re.sub(r"\s+", " ", (t or "")).strip() or "empty" for t in texts]
    w_mat = np.log1p(_word_vectorizer.transform(cleaned).toarray().astype(np.float32))
    c_mat = np.log1p(_char_vectorizer.transform(cleaned).toarray().astype(np.float32))
    combined = 0.72 * w_mat + 0.28 * c_mat
    norms = np.linalg.norm(combined, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    normalized = combined / norms
    return [[round(float(x), 6) for x in row] for row in normalized]


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    model = _load_sentence_transformers()
    if model is not None:
        try:
            vecs = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            return [[round(float(x), 6) for x in row] for row in vecs]
        except Exception as exc:
            logger.warning("sentence-transformers encode failed, falling back: %s", exc)
    return _fallback_embed_batch(texts)


def embed_text(text: str) -> List[float]:
    res = embed_texts([text])
    return res[0] if res else [0.0] * EMBEDDING_DIM


def cosine_similarity(vec_a: Optional[List[float]], vec_b: Optional[List[float]]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(max(-1.0, min(1.0, np.dot(a, b) / denom)))


def active_embedding_backend() -> str:
    return "sentence_transformers" if _load_sentence_transformers() is not None else "hashed_tfidf_384"
