"""
HireX AI service (FastAPI). Internal API: only the Next.js server calls it, with
X-Service-Token. Authorisation (who may see which company's data) is enforced in Next.js;
this service additionally scopes every query by job/company id.
"""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from . import embeddings, queue, service, vectors
from .config import settings
from .llm import llm
from .parsing import ResumeParseError
from .store import db, ensure_indexes, oid, read_file

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("hirex.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    t0 = time.monotonic()
    embeddings.dimension()  # load the model once at startup (fails fast if missing)
    try:
        ensure_indexes()
    except Exception as e:
        log.error("MongoDB not reachable at startup: %s", e)
    try:
        vectors.ensure_collections()
    except Exception as e:
        log.error("Qdrant not reachable at startup: %s", e)
    log.info("startup complete in %.1fs (embedding=%s, llm=%s)", time.monotonic() - t0, embeddings.version(),
             "gemini" if llm.available else "disabled")
    if queue.enabled():
        try:
            queue.ensure_topics()
        except Exception as e:
            log.error("Kafka not reachable at startup: %s", e)
    _requeue_interrupted()
    yield


def _requeue_interrupted():
    """Background analyses run in-process; a restart interrupts them. Re-queue anything left mid-flight."""
    import threading

    try:
        stale = [str(a["_id"]) for a in db().applications.find(
            {"analysisStatus": {"$in": ["queued", "processing"]}}, {"_id": 1})]
    except Exception:
        return
    if not stale:
        return
    if queue.lambda_enabled():
        # Lambda retries failed asynchronous invocations itself; a cold start must not re-dispatch work that another
        # invocation may be running right now.
        return
    if queue.enabled():
        # Kafka redelivers uncommitted requests itself; re-publishing also covers requests that fell back to
        # in-process before a restart. Duplicates are skipped or served from the validated cache.
        try:
            for app_id in stale:
                queue.enqueue_analysis(app_id, reason="restart-recovery")
            log.warning("re-published %d interrupted analyses to Kafka", len(stale))
            return
        except queue.QueueUnavailable as e:
            log.error("Kafka unavailable for restart recovery, analysing in-process: %s", e)
    log.warning("re-queuing %d analyses interrupted by a restart", len(stale))

    def worker():
        for app_id in stale:
            service.analyze_application(app_id)

    threading.Thread(target=worker, name="requeue", daemon=True).start()


app = FastAPI(title="HireX AI service", version="2.0", lifespan=lifespan)


def require_token(x_service_token: str | None = Header(default=None)):
    if settings.service_token and x_service_token != settings.service_token:
        raise HTTPException(401, "invalid service token")


@app.exception_handler(ValueError)
async def value_error(_, exc: ValueError):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(KeyError)
async def key_error(_, exc: KeyError):
    return JSONResponse({"error": str(exc).strip("'")}, status_code=404)


@app.exception_handler(vectors.VectorStoreUnavailable)
async def vector_error(_, exc):
    return JSONResponse({"error": "Vector search is temporarily unavailable.", "detail": str(exc)[:200]},
                        status_code=503)


@app.get("/health")
def health():
    mongo_ok = True
    try:
        db().command("ping")
    except Exception:
        mongo_ok = False
    q_ok = vectors.healthy()
    return {"status": "ok" if mongo_ok and q_ok else "degraded",
            "mongo": mongo_ok, "vectors": {"store": vectors.store_name(), "ok": q_ok},
            "qdrant": q_ok,  # kept for older clients; means "vector store healthy"
            "embedding_model": embeddings.version(),
            "llm": {"configured": llm.available, "providers": llm.provider_order(),
                    "gemini_models": llm.chain if llm.pool is not None else [],
                    "other_models": {n: p.models for n, p in llm.providers.items()}, "stats": llm.stats},
            "queue": queue.health(), "pipeline_version": settings.pipeline_version}


v1 = Depends(require_token)


# ------------------------------------------------------------------ résumés
@app.post("/v1/resumes", dependencies=[v1])
async def upload_resume(file: UploadFile = File(...), user_id: str | None = Form(None),
                        source: str = Form("application")):
    data = await file.read(settings.max_upload_bytes + 1)
    try:
        return service.ingest_resume(data, file.filename or "resume", user_id, source)
    except ResumeParseError as e:
        return JSONResponse({"error": str(e), "code": e.code}, status_code=422)


@app.get("/v1/resumes/{resume_id}", dependencies=[v1])
def get_resume(resume_id: str):
    doc = service.get_resume_doc(resume_id)
    if not doc:
        raise HTTPException(404, "résumé not found")
    return service.public_resume(doc)


@app.get("/v1/resumes/{resume_id}/file", dependencies=[v1])
def get_resume_file(resume_id: str):
    doc = service.get_resume_doc(resume_id)
    if not doc:
        raise HTTPException(404, "résumé not found")
    return Response(read_file(doc["filePath"]), media_type=doc["content_type"],
                    headers={"Content-Disposition": f'inline; filename="{Path(doc["filename"]).name}"'})


# ------------------------------------------------------------------ jobs
@app.post("/v1/jobs/{job_id}/index", dependencies=[v1])
def index_job(job_id: str):
    return service.index_job(job_id)


@app.delete("/v1/jobs/{job_id}", dependencies=[v1])
def delete_job(job_id: str):
    service.delete_job(job_id)
    return {"deleted": True}


@app.get("/v1/jobs/{job_id}/candidates", dependencies=[v1])
def job_candidates(job_id: str, scope: str = "company", top_k: int = 10):
    if scope not in ("company", "job"):
        raise HTTPException(400, "scope must be company or job")
    return service.search_candidates(job_id, scope, max(1, min(top_k, 50)))


# ------------------------------------------------------------------ applications
@app.post("/v1/applications/{app_id}/analyze", status_code=202, dependencies=[v1])
def analyze(app_id: str, background: BackgroundTasks):
    res = db().applications.update_one({"_id": oid(app_id)}, {"$set": {"analysisStatus": "queued"}})
    if not res.matched_count:
        raise HTTPException(404, "application not found")
    if queue.lambda_enabled():
        try:
            queue.invoke_analysis(app_id)
            return {"status": "queued", "queue": "lambda"}
        except queue.QueueUnavailable as e:   # under Mangum a background task still completes before the reply
            log.error("lambda dispatch failed, analysing in this invocation: %s", e)
    if queue.enabled():
        try:
            queue.enqueue_analysis(app_id)
            return {"status": "queued", "queue": "kafka"}
        except queue.QueueUnavailable as e:   # never drop the request: fall back to in-process
            log.error("kafka unavailable, analysing in-process: %s", e)
    background.add_task(service.analyze_application, app_id)
    return {"status": "queued", "queue": "in-process"}


@app.post("/v1/applications/{app_id}/analyze/sync", dependencies=[v1])
def analyze_sync(app_id: str):
    """Blocking variant used by the seed script and tests."""
    service.analyze_application(app_id)
    app_doc = db().applications.find_one({"_id": oid(app_id)}, {"analysisStatus": 1, "analysisError": 1,
                                                                 "aiAnalysis.cumulative_ranking_score": 1})
    return {"status": app_doc.get("analysisStatus"), "error": app_doc.get("analysisError"),
            "score": (app_doc.get("aiAnalysis") or {}).get("cumulative_ranking_score")}


@app.delete("/v1/applications/{app_id}", dependencies=[v1])
def delete_application_data(app_id: str):
    """Withdrawal: remove the application's analysis inputs from the AI side (résumé copy, vector, file if unused).
    The Next.js route deletes the application document itself after this succeeds."""
    return service.delete_application_data(app_id)


# ------------------------------------------------------------------ candidates
@app.get("/v1/candidates/{user_id}/recommendations", dependencies=[v1])
def recommendations(user_id: str, top_k: int = 8):
    return service.recommend_jobs(user_id, max(1, min(top_k, 25)))


class CheckRequest(BaseModel):
    job_id: str


@app.post("/v1/candidates/{user_id}/check", dependencies=[v1])
def resume_check(user_id: str, req: CheckRequest):
    try:
        return service.check_resume(user_id, req.job_id)
    except KeyError as e:
        raise HTTPException(404, str(e))


# ------------------------------------------------------------------ assistant
class ChatRequest(BaseModel):
    job_id: str
    messages: list[dict] = Field(min_length=1)
    application_ids: list[str] = Field(default_factory=list)


@app.post("/v1/assistant/chat", dependencies=[v1])
def chat(req: ChatRequest):
    return service.assistant_chat(req.job_id, req.messages, req.application_ids)


# ------------------------------------------------------------------ maintenance
@app.post("/v1/admin/reindex", dependencies=[v1])
def reindex():
    vectors.ensure_collections()
    jobs = [service.index_job(str(j["_id"])) for j in db().jobs.find({}, {"_id": 1})]
    apps = 0
    for a in db().applications.find({"analysisStatus": "complete", "resumeDoc": {"$ne": None}}):
        doc = service.get_resume_doc(str(a["resumeDoc"]))
        if doc and doc.get("docVector"):
            import numpy as np
            vectors.upsert(vectors.APPS, str(a["_id"]), np.asarray(doc["docVector"], dtype=np.float32), {
                "company_id": str(a["company"]), "job_id": str(a["job"]), "user_id": str(a["user"]),
                "resume_id": str(doc["_id"])})
            apps += 1
    return {"jobs": len(jobs), "applications": apps}


@app.get("/v1/fairness/report", dependencies=[v1])
def fairness_report():
    p = Path(__file__).resolve().parent.parent / "fairness" / "reports" / "latest.json"
    if not p.exists():
        raise HTTPException(404, "No fairness report yet. Run: python -m fairness.run_audit")
    return JSONResponse(content=__import__("json").loads(p.read_text()))
