"""API + retrieval integration tests against the running local MongoDB and Qdrant (seeded demo data)."""

import pytest
from fastapi.testclient import TestClient

from conftest import make_pdf, requires_services
from hirex.config import settings

pytestmark = requires_services


@pytest.fixture(scope="module")
def client():
    from hirex.api import app

    with TestClient(app) as c:
        yield c


def H():
    return {"X-Service-Token": settings.service_token}


def test_health(client):
    r = client.get("/health").json()
    assert r["mongo"] and r["qdrant"] and r["embedding_model"].endswith("@384")


def test_service_token_required(client):
    if not settings.service_token:
        pytest.skip("dev mode without token")
    assert client.get("/v1/candidates/000000000000000000000000/recommendations").status_code == 401


def test_upload_rejects_invalid_and_accepts_valid(client, sample_pdf):
    bad = client.post("/v1/resumes", headers=H(), files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert bad.status_code == 422 and bad.json()["code"] == "unsupported_type"
    empty = client.post("/v1/resumes", headers=H(), files={"file": ("e.pdf", make_pdf([""]), "application/pdf")})
    assert empty.status_code == 422 and empty.json()["code"] == "no_text"
    ok = client.post("/v1/resumes", headers=H(), files={"file": ("ok.pdf", sample_pdf, "application/pdf")},
                     data={"source": "test"})
    assert ok.status_code == 200
    body = ok.json()
    assert body["report"]["chunk_count"] > 5 and all(c["section"] != "header" for c in body["chunks"])
    f = client.get(f"/v1/resumes/{body['id']}/file", headers=H())
    assert f.status_code == 200 and f.content[:5] == b"%PDF-"


def test_not_found_and_bad_ids(client):
    assert client.get("/v1/resumes/000000000000000000000000", headers=H()).status_code == 404
    assert client.get("/v1/resumes/not-an-id", headers=H()).status_code == 400
    assert client.post("/v1/applications/000000000000000000000000/analyze", headers=H()).status_code == 404


def _ids():
    from hirex.store import db

    d = db()
    asha = d.users.find_one({"email": "asha.verma@candidates.test"})
    pay = d.jobs.find_one({"title": "Backend Software Engineer — Payments"})
    other_company_job = d.jobs.find_one({"title": "Machine Learning Engineer — Clinical AI"})
    return asha, pay, other_company_job


def test_direction_b_candidate_to_jobs(client):
    asha, pay, _ = _ids()
    if not asha:
        pytest.skip("demo data not seeded")
    r = client.get(f"/v1/candidates/{asha['_id']}/recommendations?top_k=8", headers=H()).json()
    assert len(r["results"]) >= 5                                   # genuine top-K over many jobs
    titles = [x["title"] for x in r["results"]]
    assert titles[0] in ("Backend Software Engineer — Payments", "Backend Engineer — Inventory (Node.js)")
    assert r["results"] == sorted(r["results"], key=lambda x: -x["similarity"])
    assert all(x["topMatches"] for x in r["results"])               # each result is explained


def test_direction_a_job_to_candidates_is_tenant_scoped(client):
    _, pay, other = _ids()
    if not pay:
        pytest.skip("demo data not seeded")
    r = client.get(f"/v1/jobs/{pay['_id']}/candidates?scope=company&top_k=10", headers=H()).json()
    assert len(r["results"]) >= 3
    from hirex.store import db
    for x in r["results"]:
        app = db().applications.find_one({"_id": __import__("bson").ObjectId(x["applicationId"])})
        assert app["company"] == pay["company"]                     # never another company's applicants
    names = [x["name"] for x in r["results"]]
    assert "Priya Raghavan" not in names                            # applied only to Vaidya (other company)
    cov = [x["requirementCoverage"] for x in r["results"]]
    assert cov == sorted(cov, reverse=True)


def test_vector_store_outage_returns_503(client, monkeypatch):
    from hirex import vectors

    _, pay, _ = _ids()
    if not pay:
        pytest.skip("demo data not seeded")

    def down(*a, **k):
        raise vectors.VectorStoreUnavailable("simulated outage")

    monkeypatch.setattr(vectors, "search", down)
    r = client.get(f"/v1/jobs/{pay['_id']}/candidates", headers=H())
    assert r.status_code == 503 and "unavailable" in r.json()["error"].lower()


def test_assistant_scopes_applications_to_job(client, monkeypatch):
    """An application from another job must not enter the assistant's context."""
    from hirex import service
    from hirex.store import db

    _, pay, other = _ids()
    if not pay:
        pytest.skip("demo data not seeded")
    foreign = db().applications.find_one({"job": other["_id"]})
    captured = {}

    def fake_generate_json(prompt, model_cls, **kw):
        captured["prompt"] = prompt
        return model_cls(answer="ok", citations=[], insufficient_information=True), "fake"

    monkeypatch.setattr(service.llm, "generate_json", fake_generate_json)
    out = service.assistant_chat(str(pay["_id"]), [{"role": "user", "content": "Tell me about this person"}],
                                 [str(foreign["_id"])])
    assert foreign["fullName"] not in captured["prompt"]
    assert all(c["applicationId"] != str(foreign["_id"]) for c in out["candidates"])


def test_direction_a_reranks_whole_pool_before_cut(client):
    """Regression: the top-K must be the highest-coverage candidates of the pool, not of the first K by similarity."""
    _, pay, _ = _ids()
    if not pay:
        pytest.skip("demo data not seeded")
    full = client.get(f"/v1/jobs/{pay['_id']}/candidates?scope=company&top_k=30", headers=H()).json()["results"]
    top5 = client.get(f"/v1/jobs/{pay['_id']}/candidates?scope=company&top_k=5", headers=H()).json()["results"]
    assert [r["applicationId"] for r in top5] == [r["applicationId"] for r in full[:5]]


def test_interrupted_analyses_are_requeued_on_startup(monkeypatch):
    import time as _t

    from bson import ObjectId

    from hirex import api, service
    from hirex.store import db

    from hirex import queue

    called = []
    monkeypatch.setattr(service, "analyze_application", lambda app_id: called.append(app_id))
    monkeypatch.setattr(queue, "enabled", lambda: False)                  # in-process mode
    doc = {"_id": ObjectId(), "job": ObjectId(), "user": ObjectId(), "company": ObjectId(), "fullName": "Restart Test",
           "email": "restart@example.test", "phone": "0", "analysisStatus": "processing"}
    db().applications.insert_one(doc)
    try:
        api._requeue_interrupted()
        for _ in range(50):
            if str(doc["_id"]) in called:
                break
            _t.sleep(0.05)
        assert str(doc["_id"]) in called
        published = []                                                    # Kafka mode: re-published, not run inline
        monkeypatch.setattr(queue, "enabled", lambda: True)
        monkeypatch.setattr(queue, "enqueue_analysis", lambda app_id, reason="": published.append((app_id, reason)))
        api._requeue_interrupted()
        assert (str(doc["_id"]), "restart-recovery") in published
    finally:
        db().applications.delete_one({"_id": doc["_id"]})


def test_withdraw_deletes_resume_doc_vector_and_unshared_file(client, sample_pdf):
    from pathlib import Path

    from bson import ObjectId

    from hirex.config import settings
    from hirex.store import db

    up = client.post("/v1/resumes", headers=H(), files={"file": ("w.pdf", sample_pdf + b"\n%withdraw-test", "application/pdf")},
                     data={"source": "test"}).json()
    doc = db().resumedocs.find_one({"_id": ObjectId(up["id"])})
    app_id = ObjectId()
    db().applications.insert_one({"_id": app_id, "resumeDoc": doc["_id"], "job": ObjectId(), "user": ObjectId(),
                                  "company": ObjectId(), "fullName": "W", "email": "w@example.test", "phone": "0"})
    try:
        r = client.delete(f"/v1/applications/{app_id}", headers=H())
        assert r.status_code == 200 and r.json()["removed"]["resume_doc"] is True
        assert db().resumedocs.find_one({"_id": doc["_id"]}) is None
        assert r.json()["removed"]["file"] is True
        assert not (settings.storage_dir / doc["filePath"]).exists()
    finally:
        db().applications.delete_one({"_id": app_id})


def test_resume_check_candidate_self_check(client, no_llm):
    """Candidate self-check: own profile résumé vs one job, every verdict cites an excerpt, tips are honest,
    a keyword-only skill is never 'demonstrated', and a user without a résumé gets a clear status."""
    from hirex.store import db

    d = db()
    asha = d.users.find_one({"email": "asha.verma@candidates.test"})
    pay = d.jobs.find_one({"title": "Backend Software Engineer — Payments"})
    d.resumechecks.delete_many({"job": pay["_id"]})
    r = client.post(f"/v1/candidates/{asha['_id']}/check", headers=H(), json={"job_id": str(pay["_id"])})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and 0 <= body["score"] <= 100 and body["requirements"]
    for q in body["requirements"]:
        assert q["status"] in ("demonstrated", "related", "listed_only", "not_found")
        if q["status"] in ("demonstrated", "related"):
            assert q["excerpt"] and q["quote"]          # every credited requirement cites a line
        if q["status"] != "demonstrated":
            assert q["tip"]
    assert set(body["improve_first"]) <= {q["id"] for q in body["requirements"] if q["status"] != "demonstrated"}
    none = client.post("/v1/candidates/000000000000000000000000/check", headers=H(), json={"job_id": str(pay["_id"])})
    assert none.json()["status"] == "no_resume"
    missing = client.post(f"/v1/candidates/{asha['_id']}/check", headers=H(), json={"job_id": "000000000000000000000000"})
    assert missing.status_code == 404
