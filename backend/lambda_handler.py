"""AWS Lambda entry point for the HireX AI service (container image, see Dockerfile.lambda).

Two kinds of event reach this function:
- HTTP requests from the Lambda Function URL, served by the FastAPI app through Mangum;
- {"hirex_task": "analyze", ...} events, the asynchronous self-invocations that POST /v1/applications/{id}/analyze
  dispatches (hirex.queue.invoke_analysis). They run the same handler as the Kafka worker, including the
  already-analysed check, so a retried or duplicate event is skipped.
"""
import logging
import time

from mangum import Mangum

from hirex import embeddings, vectors, worker
from hirex.api import app
from hirex.store import ensure_indexes

logging.getLogger().setLevel(logging.INFO)
log = logging.getLogger("hirex.lambda")

_ready = False


def _init_once():
    """One-time setup per container. Done on the first event, not at import: loading the model can take longer than
    Lambda's 10-second init phase, which would restart the init and waste the time."""
    global _ready
    if _ready:
        return
    t0 = time.monotonic()
    embeddings.dimension()
    for step, fn in (("mongo indexes", ensure_indexes), ("qdrant collections", vectors.ensure_collections)):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - /health reports what is unreachable
            log.error("%s not ready at cold start: %s", step, e)
    _ready = True
    log.info("cold start ready in %.1fs", time.monotonic() - t0)


_http = Mangum(app, lifespan="off")


def handler(event, context):
    _init_once()
    if isinstance(event, dict) and event.get("hirex_task") == "analyze":
        status = worker.handle(event, "lambda")
        return {"application_id": event.get("application_id"), "status": status}
    return _http(event, context)
