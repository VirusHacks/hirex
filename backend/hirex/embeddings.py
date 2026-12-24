"""
Local sentence embeddings (all-MiniLM-L6-v2, the model used in the original notebook).

Notes:
  * MiniLM truncates input at 256 word pieces, so whole résumés are never embedded as
    one string. Documents are represented as the normalised mean of their chunk
    embeddings, and explanations use chunk-level similarity.
  * Vectors are L2-normalised, so dot product = cosine similarity.
  * `EMBEDDING_VERSION` is stored with every vector. Records with a different
    version are re-embedded by /v1/admin/reindex.
"""

from __future__ import annotations

import logging
import threading

import numpy as np

from .config import settings

log = logging.getLogger("hirex.embeddings")
_model = None
_lock = threading.Lock()


def _get_model():
    global _model
    if _model is None:
        with _lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer

                log.info("loading embedding model %s", settings.embedding_model)
                _model = SentenceTransformer(settings.embedding_model, device="cpu")
    return _model


def dimension() -> int:
    return int(_get_model().get_sentence_embedding_dimension())


def version() -> str:
    return f"{settings.embedding_model}@{dimension()}"


def encode(texts: list[str]) -> np.ndarray:
    """Encode texts → (n, d) float32, L2-normalised. Empty strings map to zero vectors."""
    if not texts:
        return np.zeros((0, dimension()), dtype=np.float32)
    clean = [t.strip() for t in texts]
    idx = [i for i, t in enumerate(clean) if t]
    out = np.zeros((len(clean), dimension()), dtype=np.float32)
    if idx:
        vecs = _get_model().encode([clean[i] for i in idx], batch_size=64, normalize_embeddings=True,
                                   show_progress_bar=False, convert_to_numpy=True)
        out[idx] = vecs.astype(np.float32)
    return out


def mean_vector(vectors: np.ndarray) -> np.ndarray | None:
    """Normalised mean of non-zero rows; None when there is nothing to average."""
    if vectors.size == 0:
        return None
    rows = vectors[np.linalg.norm(vectors, axis=1) > 0]
    if len(rows) == 0:
        return None
    m = rows.mean(axis=0)
    n = np.linalg.norm(m)
    return (m / n).astype(np.float32) if n > 0 else None


def cosine_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Cosine similarity of L2-normalised rows. numpy 2.x on Apple Accelerate emits spurious
    matmul RuntimeWarnings, so they are silenced here and non-finite values are zeroed."""
    with np.errstate(all="ignore"):
        s = a @ b.T
    return np.nan_to_num(s, nan=0.0, posinf=0.0, neginf=0.0)
