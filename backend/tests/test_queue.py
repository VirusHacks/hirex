"""Kafka analysis queue: dispatch, fallback, duplicate handling, and a real round trip through a worker."""

import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from conftest import requires_services
from hirex import queue, worker
from hirex.config import settings


def H():
    return {"X-Service-Token": settings.service_token}


def _kafka_up() -> bool:
    if not settings.kafka_bootstrap:
        return False
    return queue.health().get("ok", False)


requires_kafka = pytest.mark.skipif(not _kafka_up(), reason="Kafka not running")


def _some_app():
    from hirex.store import db

    return db().applications.find_one({"analysisStatus": "complete"})


@requires_services
def test_analyze_falls_back_in_process_when_kafka_refuses(monkeypatch):
    from hirex import api, service

    app_doc = _some_app()
    ran = []
    monkeypatch.setattr(service, "analyze_application", lambda a: ran.append(a))
    monkeypatch.setattr(queue, "enabled", lambda: True)

    def refuse(*a, **k):
        raise queue.QueueUnavailable("broker down")

    monkeypatch.setattr(queue, "enqueue_analysis", refuse)
    from hirex.store import db

    try:
        with TestClient(api.app) as c:
            r = c.post(f"/v1/applications/{app_doc['_id']}/analyze", headers=H())
        assert r.status_code == 202 and r.json()["queue"] == "in-process"
        assert str(app_doc["_id"]) in ran            # the request was not dropped
    finally:                                         # the stubbed analysis left it 'queued': restore the demo record
        db().applications.update_one({"_id": app_doc["_id"]}, {"$set": {"analysisStatus": "complete"}})


@requires_services
def test_redelivered_request_is_skipped():
    app_doc = _some_app()
    done = app_doc["analysisCompletedAt"]
    if done.tzinfo is None:
        done = done.replace(tzinfo=timezone.utc)
    if (app_doc.get("aiAnalysis") or {}).get("pipeline_version") != settings.pipeline_version:
        pytest.skip("demo analysis predates the current pipeline version")
    before = (done - timedelta(minutes=1)).isoformat()
    after = (done + timedelta(minutes=1)).isoformat()
    assert worker.already_done(str(app_doc["_id"]), before) is True     # duplicate of an old request: skip
    assert worker.already_done(str(app_doc["_id"]), after) is False     # a newer request must run


@requires_services
@requires_kafka
def test_round_trip_through_kafka(monkeypatch):
    """enqueue → a consumer in the worker group receives it → handle() analyses → completion event published."""
    from confluent_kafka import Consumer
    from hirex import service

    app_doc = _some_app()
    app_id = str(app_doc["_id"])
    monkeypatch.setattr(service, "analyze_application", lambda a: None)   # pipeline itself is tested elsewhere
    group = f"hirex-test-{uuid.uuid4().hex[:8]}"                          # private group: never steals demo work
    c = Consumer(queue._conf(**{"group.id": group, "auto.offset.reset": "latest", "enable.auto.commit": False}))
    c.subscribe([queue.TOPIC_REQUESTS])
    for _ in range(20):                                                   # wait for partition assignment
        c.poll(0.5)
        if c.assignment():
            break
    queue.enqueue_analysis(app_id, reason="test")
    got = None
    for _ in range(40):
        m = c.poll(0.5)
        if m is not None and not m.error() and m.key() == app_id.encode():
            got = json.loads(m.value())
            break
    c.close()
    assert got and got["application_id"] == app_id and got["reason"] == "test"
    assert datetime.fromisoformat(got["requested_at"]) <= datetime.now(timezone.utc)
    assert worker.handle(got, "test-worker") in ("complete", "failed", "skipped")


# ------------------------------------------------------------------------------------------------- AWS Lambda mode
@requires_services
def test_lambda_mode_dispatches_an_async_self_invocation(monkeypatch):
    """On Lambda, /analyze must not run work after replying: it invokes its own function with InvocationType=Event."""
    import sys
    import types

    from hirex import api
    from hirex.store import db

    calls = []

    class FakeLambda:
        def invoke(self, **kw):
            calls.append(kw)

    monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=lambda name: FakeLambda()))
    monkeypatch.setattr(queue, "lambda_enabled", lambda: True)
    monkeypatch.setattr(queue, "settings", types.SimpleNamespace(**{**settings.__dict__, "lambda_function": "hirex-ai"}))
    app_doc = _some_app()
    try:
        with TestClient(api.app) as c:
            r = c.post(f"/v1/applications/{app_doc['_id']}/analyze", headers=H())
        assert r.status_code == 202 and r.json()["queue"] == "lambda"
        assert len(calls) == 1 and calls[0]["InvocationType"] == "Event" and calls[0]["FunctionName"] == "hirex-ai"
        payload = json.loads(calls[0]["Payload"])
        assert payload["hirex_task"] == "analyze" and payload["application_id"] == str(app_doc["_id"])
    finally:
        db().applications.update_one({"_id": app_doc["_id"]}, {"$set": {"analysisStatus": "complete"}})


@requires_services
def test_lambda_dispatch_failure_still_analyses(monkeypatch):
    from hirex import api, service
    from hirex.store import db

    ran = []
    monkeypatch.setattr(service, "analyze_application", lambda a: ran.append(a))
    monkeypatch.setattr(queue, "lambda_enabled", lambda: True)

    def refuse(*a, **k):
        raise queue.QueueUnavailable("throttled")

    monkeypatch.setattr(queue, "invoke_analysis", refuse)
    monkeypatch.setattr(queue, "enabled", lambda: False)
    app_doc = _some_app()
    try:
        with TestClient(api.app) as c:
            r = c.post(f"/v1/applications/{app_doc['_id']}/analyze", headers=H())
        assert r.status_code == 202 and str(app_doc["_id"]) in ran
    finally:
        db().applications.update_one({"_id": app_doc["_id"]}, {"$set": {"analysisStatus": "complete"}})
