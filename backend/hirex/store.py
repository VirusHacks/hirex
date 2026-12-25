"""MongoDB access (shared database with the Next.js app) and résumé file storage."""

from __future__ import annotations

import logging
from pathlib import Path

from bson import ObjectId
from pymongo import MongoClient
from pymongo.database import Database

from .config import settings

log = logging.getLogger("hirex.store")
_client: MongoClient | None = None


def db() -> Database:
    global _client
    if _client is None:
        _client = MongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=settings.mongo_timeout_ms, tz_aware=True)
    return _client.get_default_database("hirex")


def oid(value: str | ObjectId) -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    if not ObjectId.is_valid(value):
        raise ValueError(f"invalid id: {value!r}")
    return ObjectId(value)


def ensure_indexes() -> None:
    d = db()
    d.resumedocs.create_index("sha256")
    d.resumedocs.create_index([("user", 1), ("createdAt", -1)])
    d.resumechecks.create_index([("resume", 1), ("job", 1), ("pipeline_version", 1)], unique=True)
    # One application per (job, user): enforces duplicate-submission protection at the DB level.
    try:
        d.applications.create_index([("job", 1), ("user", 1)], unique=True, name="uniq_job_user")
    except Exception as e:  # existing duplicates in old data: log, don't crash
        log.warning("could not create unique application index: %s", e)


# ----------------------------------------------------------------------------- files
def _path_for(sha256: str, content_type: str) -> Path:
    ext = ".pdf" if content_type == "application/pdf" else ".docx"
    return settings.storage_dir / sha256[:2] / f"{sha256}{ext}"


def save_file(sha256: str, content_type: str, data: bytes) -> str:
    p = _path_for(sha256, content_type)
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_bytes(data)
    return str(p.relative_to(settings.storage_dir))


def read_file(rel_path: str) -> bytes:
    p = (settings.storage_dir / rel_path).resolve()
    if settings.storage_dir.resolve() not in p.parents:
        raise ValueError("path outside storage")
    return p.read_bytes()
