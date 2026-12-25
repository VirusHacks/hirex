"""
Analysis worker: consumes `hirex.analysis.requests` from Kafka and runs the evidence pipeline.

    python -m hirex.worker --name w1        # run as many as there are partitions (default 6)

Commits each offset only after the analysis is saved (at-least-once). A redelivered request for an application that
was already analysed after the request was made is skipped, so duplicates cost nothing.
"""

from __future__ import annotations

import argparse
import json
import logging
import signal
import time
from datetime import datetime

from . import embeddings, queue, service
from .config import settings
from .store import db, oid

log = logging.getLogger("hirex.worker")


def already_done(app_id: str, requested_at: str | None) -> bool:
    app = db().applications.find_one({"_id": oid(app_id)}, {"analysisStatus": 1, "analysisCompletedAt": 1,
                                                            "aiAnalysis.pipeline_version": 1})
    if not app or app.get("analysisStatus") != "complete" or not requested_at:
        return False
    done = app.get("analysisCompletedAt")
    same_version = (app.get("aiAnalysis") or {}).get("pipeline_version") == settings.pipeline_version
    try:
        req = datetime.fromisoformat(requested_at)
        if done is not None and done.tzinfo is None:
            done = done.replace(tzinfo=req.tzinfo)
        return bool(same_version and done and done >= req)
    except ValueError:
        return False


def handle(payload: dict, name: str) -> str:
    """Process one request. Returns 'skipped', 'complete' or 'failed'."""
    app_id = payload["application_id"]
    if payload.get("reason") == "test":            # published by the test suite to check delivery only
        return "skipped"
    if already_done(app_id, payload.get("requested_at")):
        log.info("[%s] skip %s (already analysed after this request)", name, app_id)
        return "skipped"
    t0 = time.monotonic()
    service.analyze_application(app_id)
    app = db().applications.find_one({"_id": oid(app_id)}, {"analysisStatus": 1, "aiAnalysis.cumulative_ranking_score": 1})
    status = (app or {}).get("analysisStatus", "failed")
    score = ((app or {}).get("aiAnalysis") or {}).get("cumulative_ranking_score")
    ms = int((time.monotonic() - t0) * 1000)
    queue.publish_completed(app_id, status, name, score, ms)
    log.info("[%s] %s %s score=%s in %d ms", name, status, app_id, score, ms)
    return status


def run(name: str) -> None:
    from confluent_kafka import Consumer, KafkaError

    if not queue.enabled():
        raise SystemExit("KAFKA_BOOTSTRAP is not set; the API runs analyses in-process instead.")
    embeddings.dimension()                       # load the embedding model before taking work
    queue.ensure_topics()
    c = Consumer(queue._conf(**{"group.id": queue.GROUP, "client.id": f"hirex-{name}", "enable.auto.commit": False,
                                "auto.offset.reset": "earliest", "max.poll.interval.ms": 900000,
                                "session.timeout.ms": 45000}))
    c.subscribe([queue.TOPIC_REQUESTS],
                on_assign=lambda _c, parts: log.info("[%s] assigned partitions %s", name, [p.partition for p in parts]))
    stop = {"flag": False}
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.update(flag=True))
    log.info("[%s] consuming %s as group %s", name, queue.TOPIC_REQUESTS, queue.GROUP)
    try:
        while not stop["flag"]:
            msg = c.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    log.warning("[%s] consumer error: %s", name, msg.error())
                continue
            try:
                payload = json.loads(msg.value())
            except (TypeError, ValueError):
                log.error("[%s] dropping malformed message at %s/%s", name, msg.partition(), msg.offset())
                c.commit(message=msg, asynchronous=False)
                continue
            handle(payload, name)                  # analyze_application records failures on the application itself
            c.commit(message=msg, asynchronous=False)
    finally:
        c.close()
        log.info("[%s] stopped", name)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="w1")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    run(args.name)


if __name__ == "__main__":
    main()
