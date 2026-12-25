"""
Vector index for the two retrieval directions, on Qdrant (default) or MongoDB Atlas Vector Search (VECTOR_STORE=atlas).

  hirex_jobs          one point per active job          (candidate → jobs)
  hirex_applications  one point per analysed application (job → candidates)

Point ids are UUID5 of the Mongo ObjectId, so they are stable and re-indexing is idempotent.
Payloads carry company_id / job_id so retrieval is always filtered to the caller's tenant.

Both stores expose the same functions and return hits with `.payload` and `.score` (raw cosine similarity), so callers
do not know which one is configured. The Atlas store keeps one document per point in `vec_<collection>`, with the
filter fields at the top level and a `vectorSearch` index named `vector_index`.
"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.http import models as qm  # used by the Qdrant store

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


def _q_ensure_collections() -> None:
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


def _q_upsert(collection: str, mongo_id: str, vector: np.ndarray, payload: dict) -> None:
    try:
        client().upsert(collection, points=[qm.PointStruct(
            id=point_id(mongo_id), vector=vector.tolist(),
            payload={**payload, "mongo_id": str(mongo_id), "embedding_version": embeddings.version()})])
    except Exception as e:
        raise VectorStoreUnavailable(f"Qdrant upsert failed: {e}") from e


def _q_delete(collection: str, mongo_id: str) -> None:
    try:
        client().delete(collection, points_selector=qm.PointIdsList(points=[point_id(mongo_id)]))
    except Exception as e:
        raise VectorStoreUnavailable(f"Qdrant delete failed: {e}") from e


def _q_search(collection: str, vector: np.ndarray, *, top_k: int, must: dict | None = None,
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


def _q_healthy() -> bool:
    try:
        client().get_collections()
        return True
    except Exception:
        return False


# ------------------------------------------------------------------------------------------- MongoDB Atlas store
FILTER_FIELDS = ("company_id", "job_id", "user_id", "is_active")
INDEX = "vector_index"


@dataclass
class Hit:
    payload: dict
    score: float


def _a_coll(collection: str):
    from .store import db

    return db()[f"vec_{collection}"]


def _a_definition(dim: int) -> dict:
    return {"fields": [{"type": "vector", "path": "vector", "numDimensions": dim, "similarity": "cosine"},
                       *({"type": "filter", "path": f} for f in FILTER_FIELDS)]}


def _a_ensure_collections(wait: float = 0) -> None:
    from pymongo.operations import SearchIndexModel

    from .store import db

    dim = embeddings.dimension()
    have = set(db().list_collection_names())
    for name in (JOBS, APPS):
        coll = _a_coll(name)
        if coll.name not in have:
            db().create_collection(coll.name)
        idx = {i["name"]: i for i in coll.list_search_indexes()}
        if INDEX not in idx:
            coll.create_search_index(SearchIndexModel(definition=_a_definition(dim), name=INDEX, type="vectorSearch"))
            log.info("created Atlas vector index on %s (dim %s)", coll.name, dim)
        else:
            fields = (idx[INDEX].get("latestDefinition") or {}).get("fields", [])
            if any(f.get("type") == "vector" and f.get("numDimensions") != dim for f in fields):
                log.warning("vector index on %s has the wrong dimension; updating", coll.name)
                coll.update_search_index(INDEX, _a_definition(dim))
    deadline = time.monotonic() + wait            # optional: block until both indexes can be queried
    while wait and time.monotonic() < deadline:
        if all(any(i.get("name") == INDEX and i.get("queryable") for i in _a_coll(n).list_search_indexes())
               for n in (JOBS, APPS)):
            return
        time.sleep(3)


def _a_upsert(collection: str, mongo_id: str, vector: np.ndarray, payload: dict) -> None:
    doc = {**{k: payload[k] for k in FILTER_FIELDS if k in payload}, "vector": [float(x) for x in vector.tolist()],
           "payload": {**payload, "mongo_id": str(mongo_id), "embedding_version": embeddings.version()}}
    try:
        _a_coll(collection).replace_one({"_id": point_id(mongo_id)}, doc, upsert=True)
    except Exception as e:
        raise VectorStoreUnavailable(f"Atlas upsert failed: {e}") from e


def _a_delete(collection: str, mongo_id: str) -> None:
    try:
        _a_coll(collection).delete_one({"_id": point_id(mongo_id)})
    except Exception as e:
        raise VectorStoreUnavailable(f"Atlas delete failed: {e}") from e


def _a_search(collection: str, vector: np.ndarray, *, top_k: int, must: dict | None = None,
              must_not: dict | None = None) -> list[Hit]:
    flt = {**{k: v for k, v in (must or {}).items()}, **{k: {"$ne": v} for k, v in (must_not or {}).items()}}
    stage = {"index": INDEX, "path": "vector", "queryVector": [float(x) for x in vector.tolist()],
             "numCandidates": max(100, top_k * 10), "limit": top_k}
    if flt:
        stage["filter"] = flt
    try:
        rows = _a_coll(collection).aggregate([
            {"$vectorSearch": stage},
            {"$project": {"_id": 0, "payload": 1, "score": {"$meta": "vectorSearchScore"}}}])
        # Atlas reports cosine as (1 + cos) / 2; convert back so similarities match the Qdrant store.
        return [Hit(payload=r.get("payload") or {}, score=2 * float(r["score"]) - 1) for r in rows]
    except Exception as e:
        raise VectorStoreUnavailable(f"Atlas vector search failed: {e}") from e


def _a_healthy() -> bool:
    try:
        return all(any(i.get("name") == INDEX and i.get("queryable") for i in _a_coll(n).list_search_indexes())
                   for n in (JOBS, APPS))
    except Exception:
        return False


# ---------------------------------------------------------------------------------------------------- dispatch
def _atlas() -> bool:
    return settings.vector_store == "atlas"


def store_name() -> str:
    return "atlas" if _atlas() else "qdrant"


def ensure_collections(wait: float = 0) -> None:
    return _a_ensure_collections(wait) if _atlas() else _q_ensure_collections()


def upsert(collection: str, mongo_id: str, vector: np.ndarray, payload: dict) -> None:
    return (_a_upsert if _atlas() else _q_upsert)(collection, mongo_id, vector, payload)


def delete(collection: str, mongo_id: str) -> None:
    return (_a_delete if _atlas() else _q_delete)(collection, mongo_id)


def search(collection: str, vector: np.ndarray, *, top_k: int, must: dict | None = None,
           must_not: dict | None = None):
    return (_a_search if _atlas() else _q_search)(collection, vector, top_k=top_k, must=must, must_not=must_not)


def healthy() -> bool:
    return _a_healthy() if _atlas() else _q_healthy()
