"""
Qdrant vector index: the two retrieval directions.

  hirex_jobs          one point per active job          (candidate → jobs)
  hirex_applications  one point per analysed application (job → candidates)

Point ids are UUID5 of the Mongo ObjectId, so they are stable and re-indexing is idempotent.
Payloads carry company_id / job_id so retrieval is always filtered to the caller's tenant.
"""

from __future__ import annotations

import logging
import uuid

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.http import models as qm

from . import embeddings
from .config import settings

log = logging.getLogger("hirex.vectors")
JOBS = "hirex_jobs"
APPS = "hirex_applications"
_NS = uuid.UUID("6f1c0a52-7d0e-4b0b-9d8e-2a1d3f0e9c11")
_client: QdrantClient | None = None


class VectorStoreUnavailable(RuntimeError):
    pass


def client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key,
                               timeout=10 if settings.qdrant_api_key else 5)
    return _client


def point_id(mongo_id: str) -> str:
    return str(uuid.uuid5(_NS, str(mongo_id)))


def ensure_collections() -> None:
    dim = embeddings.dimension()
    c = client()
    for name in (JOBS, APPS):
        if not c.collection_exists(name):
            c.create_collection(name, vectors_config=qm.VectorParams(size=dim, distance=qm.Distance.COSINE))
        else:
            existing = c.get_collection(name).config.params.vectors.size
            if existing != dim:  # embedding model changed: rebuild (re-index repopulates it)
                log.warning("collection %s has dim %s != %s; recreating", name, existing, dim)
                c.delete_collection(name)
                c.create_collection(name, vectors_config=qm.VectorParams(size=dim, distance=qm.Distance.COSINE))
        for field in ("company_id", "job_id", "user_id", "is_active"):
            try:
                c.create_payload_index(name, field, qm.PayloadSchemaType.KEYWORD
                                       if field != "is_active" else qm.PayloadSchemaType.BOOL)
            except Exception:
                pass


def upsert(collection: str, mongo_id: str, vector: np.ndarray, payload: dict) -> None:
    try:
        client().upsert(collection, points=[qm.PointStruct(
            id=point_id(mongo_id), vector=vector.tolist(),
            payload={**payload, "mongo_id": str(mongo_id), "embedding_version": embeddings.version()})])
    except Exception as e:
        raise VectorStoreUnavailable(f"Qdrant upsert failed: {e}") from e


def delete(collection: str, mongo_id: str) -> None:
    try:
        client().delete(collection, points_selector=qm.PointIdsList(points=[point_id(mongo_id)]))
    except Exception as e:
        raise VectorStoreUnavailable(f"Qdrant delete failed: {e}") from e


def search(collection: str, vector: np.ndarray, *, top_k: int, must: dict | None = None,
           must_not: dict | None = None) -> list[qm.ScoredPoint]:
    flt = None
    if must or must_not:
        flt = qm.Filter(
            must=[qm.FieldCondition(key=k, match=qm.MatchValue(value=v)) for k, v in (must or {}).items()],
            must_not=[qm.FieldCondition(key=k, match=qm.MatchValue(value=v)) for k, v in (must_not or {}).items()],
        )
    try:
        return client().query_points(collection, query=vector.tolist(), limit=top_k, query_filter=flt,
                                     with_payload=True).points
    except Exception as e:
        raise VectorStoreUnavailable(f"Qdrant search failed: {e}") from e


def healthy() -> bool:
    try:
        client().get_collections()
        return True
    except Exception:
        return False
