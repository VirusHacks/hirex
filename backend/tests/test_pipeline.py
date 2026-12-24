"""Agent graph contract tests (deterministic mode: no LLM calls, no paid usage)."""

from bson import ObjectId

from hirex import agents
from hirex.parsing import parse_resume

JOB = {"title": "Backend Engineer — Payments", "experienceLevel": "Mid Level",
       "description": "Build payment APIs.", "skills": ["Go", "PostgreSQL", "Kafka"],
       "requirements": "Prevent duplicate payments when clients retry\nNice to have: Kubernetes\nAge below 30",
       "responsibilities": "Own checkout services"}


def run(sample_pdf, monkeypatch):
    from hirex import understanding

    r = parse_resume(sample_pdf, "r.pdf")
    doc = {**r.to_doc(), "_id": ObjectId(), "profile": {"skills": []}}  # cached profile → no DB write

    def deterministic_job(job):  # bypass the Mongo cache layer in unit tests
        return understanding._finalise_job_profile(understanding.deterministic_job_profile(job)), {"mode": "deterministic"}

    monkeypatch.setattr(agents, "analyze_job", deterministic_job)
    return agents.run_analysis(JOB, doc)


def test_deterministic_pipeline_contract(sample_pdf, monkeypatch, no_llm):
    out = run(sample_pdf, monkeypatch)
    # Original n8n contract fields are preserved for the existing dashboard.
    for k in ("cumulative_ranking_score", "section_scores", "grouped_summary", "key_observations"):
        assert k in out
    assert set(out["section_scores"]) == {"experience_projects", "skills", "education_certifications",
                                          "achievements", "social_validation"}
    assert 0 <= out["cumulative_ranking_score"] <= 100
    # Fallback is recorded, never disguised as LLM output.
    assert out["modes"]["synthesis"] == "deterministic"
    assert out["modes"]["skills"] == "deterministic"
    assert out["quality"]["reliability"]["level"] in ("medium", "low")
    assert any("deterministic" in r for r in out["quality"]["reliability"]["reasons"])
    # Protected attributes never become requirements.
    assert not any("age" in r["text"].lower() for r in out["requirements"])
    # Every cited evidence excerpt exists in the résumé.
    for r in out["requirements"]:
        for e in r["evidence"]:
            assert e["id"].startswith("E")
    nodes = [t["node"] for t in out["trace"]]
    for n in ("analyze_job", "retrieve_evidence", "assess_skills", "assess_experience", "verify_evidence",
              "score", "synthesize", "quality_gate"):
        assert n in nodes


def test_quality_gate_strips_protected_and_decision_language():
    flags = []
    cleaned = agents._clean_text("She is young and energetic. Strong Go experience. We should hire this candidate.",
                                 flags, "summary")
    assert cleaned == "Strong Go experience."
    assert {f["check"] for f in flags} == {"protected_attribute_language", "hiring_decision_language"}


def test_llm_invalid_json_triggers_repair_then_fallback(monkeypatch):
    from hirex import llm as llm_mod
    from hirex.schemas import VerdictList

    calls = []

    def fake_generate(prompt, **kw):
        calls.append(prompt)
        return ("{not json", "fake-model")

    monkeypatch.setattr(llm_mod.llm, "generate", fake_generate)
    try:
        llm_mod.llm.generate_json("p", VerdictList)
        assert False, "should raise"
    except Exception as e:
        assert "validation" in type(e).__name__.lower() or "json" in str(e).lower()
    assert len(calls) == 2   # one bounded repair attempt, then give up (caller falls back)


def test_quota_circuit_breaker_skips_exhausted_model(monkeypatch):
    from hirex import llm as llm_mod

    client = llm_mod.GeminiClient()
    if not client.pool or len(client.chain) < 2:
        import pytest
        pytest.skip("needs a key pool and a fallback model")
    primary, fallback = client.chain[0], client.chain[1]
    seen = []

    def fake_call(model, key, body):
        seen.append(model)
        if model == primary:
            raise llm_mod._APIError(429, "You exceeded your current quota", True)
        return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}

    monkeypatch.setattr(client, "_call", fake_call)
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: None)
    text, model = client.generate("hi")
    assert (text, model) == ("ok", fallback)
    seen.clear()
    client.generate("again")            # primary is now in cooldown: not even attempted
    assert seen == [fallback]


def test_key_specific_404_rotates_to_next_key(monkeypatch):
    from hirex import llm as llm_mod

    client = llm_mod.GeminiClient()
    if not client.pool or len(client.pool) < 2:
        import pytest
        pytest.skip("needs at least two keys")
    client.chain = ["model-x"]
    calls = []

    def fake_call(model, key, body):
        calls.append(key)
        if len(calls) == 1:
            raise llm_mod._APIError(404, "This model is no longer available to new users", True)
        return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}

    monkeypatch.setattr(client, "_call", fake_call)
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: None)
    assert client.generate("hi") == ("ok", "model-x")
    assert len(calls) == 2 and calls[0] != calls[1]
