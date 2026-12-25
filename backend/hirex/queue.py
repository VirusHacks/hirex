"""
Analysis job queue on Apache Kafka.

Analysing an application is slow (an LLM graph, about 13 s median), so the API never does it inline. It publishes an
`analysis requested` event keyed by application id; worker processes (`python -m hirex.worker`) in one consumer group
pull those events and run the pipeline. Scaling out is adding workers, up to the topic's partition count.

Delivery is at-least-once: the producer is idempotent with acks=all and the API flushes before answering 202, so an
accepted request is durable; a worker commits its offset only after the result is saved, so a crash means the event is
redelivered, never lost. A redelivered event for an application that is already analysed is skipped.

Without KAFKA_BOOTSTRAP the service falls back to in-process background tasks (single-process dev mode).
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone

from .config import settings

log = logging.getLogger("hirex.queue")

TOPIC_REQUESTS = "hirex.analysis.requests"
TOPIC_COMPLETED = "hirex.analysis.completed"
GROUP = "hirex-analysis-workers"

_producer = None
_lock = threading.Lock()


class QueueUnavailable(RuntimeError):
    pass


def enabled() -> bool:
    return bool(settings.kafka_bootstrap)


# ---------------------------------------------------------------------------------------------- AWS Lambda dispatch
# On Lambda nothing may run after the response is sent, so an analysis is dispatched as an asynchronous invocation of
# the same function (InvocationType=Event). Lambda queues the event, runs it in a separate invocation and retries a
# failed one twice: at-least-once, like the Kafka path. A duplicate is skipped by the same already-done check.

def lambda_enabled() -> bool:
    return bool(settings.lambda_function)


def invoke_analysis(app_id: str, reason: str = "requested") -> None:
    try:
        import boto3
        boto3.client("lambda").invoke(
            FunctionName=settings.lambda_function, InvocationType="Event",
            Payload=json.dumps({"hirex_task": "analyze", "application_id": app_id, "reason": reason,
                                "requested_at": datetime.now(timezone.utc).isoformat()}).encode())
    except Exception as e:  # noqa: BLE001 - surfaced as QueueUnavailable so the API can fall back
        raise QueueUnavailable(f"lambda dispatch failed: {e}") from e


def _conf(**extra) -> dict:
    return {"bootstrap.servers": settings.kafka_bootstrap, "client.id": "hirex", **extra}


def producer():
    global _producer
    with _lock:
        if _producer is None:
            from confluent_kafka import Producer

            _producer = Producer(_conf(**{"acks": "all", "enable.idempotence": True, "linger.ms": 5,
                                          "message.timeout.ms": 10000}))
        return _producer


def ensure_topics() -> None:
    """Create the topics if missing (partitions = max useful workers)."""
    from confluent_kafka.admin import AdminClient, NewTopic

    admin = AdminClient(_conf())
    have = admin.list_topics(timeout=5).topics
    new = [NewTopic(t, num_partitions=settings.kafka_partitions, replication_factor=1)
           for t in (TOPIC_REQUESTS, TOPIC_COMPLETED) if t not in have]
    for t, f in (admin.create_topics(new).items() if new else []):
        try:
            f.result()
            log.info("created topic %s (%d partitions)", t, settings.kafka_partitions)
        except Exception as e:  # created concurrently by another process
            log.debug("topic %s: %s", t, e)


def _send(topic: str, key: str, payload: dict, timeout: float = 10.0) -> None:
    p = producer()
    err: list = []
    p.produce(topic, key=key.encode(), value=json.dumps(payload).encode(),
              on_delivery=lambda e, m: err.append(e) if e else None)
    left = p.flush(timeout)
    if left or err:
        raise QueueUnavailable(f"kafka delivery failed: {err[0] if err else 'timeout'}")


def enqueue_analysis(app_id: str, reason: str = "requested") -> None:
    """Durably publish an analysis request. Raises QueueUnavailable if Kafka does not acknowledge it."""
    _send(TOPIC_REQUESTS, app_id, {"application_id": app_id, "reason": reason,
                                   "requested_at": datetime.now(timezone.utc).isoformat()})


def publish_completed(app_id: str, status: str, worker: str, score=None, duration_ms=None) -> None:
    if not enabled():                  # Lambda or in-process mode: the saved analysis is the completion record
        return
    try:
        _send(TOPIC_COMPLETED, app_id, {"application_id": app_id, "status": status, "worker": worker, "score": score,
                                        "duration_ms": duration_ms, "at": datetime.now(timezone.utc).isoformat()}, 5.0)
    except QueueUnavailable as e:  # the result is already saved; the event is informational
        log.warning("completion event not published for %s: %s", app_id, e)


def health() -> dict:
    if lambda_enabled():
        return {"mode": "lambda", "ok": True, "dispatch": "async self-invocation", "function": settings.lambda_function}
    if not enabled():
        return {"mode": "in-process", "ok": True}
    try:
        from confluent_kafka.admin import AdminClient

        md = AdminClient(_conf()).list_topics(timeout=3)
        t = md.topics.get(TOPIC_REQUESTS)
        return {"mode": "kafka", "ok": True, "brokers": len(md.brokers),
                "partitions": len(t.partitions) if t else 0}
    except Exception as e:
        return {"mode": "kafka", "ok": False, "error": str(e)[:120]}
