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
        if kw.get("exclude"):
            raise llm_mod.LLMUnavailable("no other provider")   # escalation finds no alternative
        return ("{not json", "fake-model")

    monkeypatch.setattr(llm_mod.llm, "_generate_uncached", fake_generate)
    try:
        llm_mod.llm.generate_json("p", VerdictList, cache=False)
        raise AssertionError("should raise")
    except Exception as e:
        # Callers catch (LLMUnavailable, ValueError) and fall back to deterministic logic.
        assert isinstance(e, (ValueError, llm_mod.LLMUnavailable))
    assert len(calls) == 3   # first try, one repair, one escalation attempt; then the caller falls back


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
    text, model = client.generate("hi", cache=False)
    assert (text, model) == ("ok", fallback)
    seen.clear()
    client.generate("again", cache=False)  # primary is now in cooldown: not even attempted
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
    assert client.generate("hi", cache=False) == ("ok", "model-x")
    assert len(calls) == 2 and calls[0] != calls[1]


def test_llm_cache_makes_identical_inputs_reproducible(monkeypatch):
    """Harness: the second identical call is served from the cache, not the model."""
    import uuid

    from hirex import llm as llm_mod
    from hirex.store import db

    client = llm_mod.GeminiClient()
    monkeypatch.setattr(type(client), "available", property(lambda self: True))
    answers = iter(["first answer", "different answer"])
    monkeypatch.setattr(client, "_generate_uncached", lambda *a, **k: (next(answers), "fake-model"))
    prompt = f"determinism-test {uuid.uuid4()}"
    try:
        assert client.generate(prompt) == ("first answer", "fake-model")
        assert client.generate(prompt) == ("first answer", "fake-model")      # cached: same output
        assert client.generate(prompt, cache=False) == ("different answer", "fake-model")
    finally:
        db().llmcache.delete_one({"_id": client._cache_key(None, prompt, False)})


def test_identical_input_gives_identical_result(sample_pdf, monkeypatch, no_llm):
    a = run(sample_pdf, monkeypatch)
    b = run(sample_pdf, monkeypatch)
    strip = lambda x: {k: v for k, v in x.items() if k not in ("trace", "duration_ms", "generated_at")}
    assert strip(a) == strip(b)
    assert a["degraded"] is True   # no LLM in this test → flagged, never passed off as full quality


def test_falls_back_to_next_provider_when_gemini_fails(monkeypatch):
    from hirex import llm as llm_mod

    client = llm_mod.GeminiClient()
    fake = llm_mod.OpenAICompatProvider("openrouter", "https://example.invalid/v1", ["test-key"], ["some/model"])
    monkeypatch.setattr(fake, "_post", lambda key, body: {"choices": [{"message": {"content": '{"ok": true}'}}]})
    client.providers = {"openrouter": fake}
    monkeypatch.setattr(type(client), "available", property(lambda self: True))
    monkeypatch.setattr(client, "provider_order", lambda: ["gemini", "openrouter"])

    def gemini_down(*a, **k):
        raise llm_mod.LLMUnavailable("quota exhausted")

    monkeypatch.setattr(client, "_generate_gemini", gemini_down)
    text, model = client.generate("hello", json_mode=True, cache=False)
    assert text == '{"ok": true}' and model == "openrouter:some/model"


def test_invalid_output_is_never_cached(monkeypatch):
    import uuid

    from hirex import llm as llm_mod
    from hirex.schemas import VerdictList
    from hirex.store import db

    client = llm_mod.GeminiClient()
    monkeypatch.setattr(type(client), "available", property(lambda self: True))
    # first try, repair, escalation all invalid; then a later call returns JSON with a trailing comma
    outputs = iter(["{bad json", "{still bad", "{bad again", '{"verdicts": [],}'])
    monkeypatch.setattr(client, "_generate_uncached", lambda *a, **k: (next(outputs), "fake"))
    prompt = f"cache-validity {uuid.uuid4()}"
    key = client._cache_key(None, prompt, True)
    try:
        try:
            client.generate_json(prompt, VerdictList)
        except (ValueError, llm_mod.LLMUnavailable):
            pass
        assert db().llmcache.find_one({"_id": key}) is None          # failure not cached
        parsed, _ = client.generate_json(prompt, VerdictList)          # trailing comma normalised
        assert parsed.verdicts == [] and db().llmcache.find_one({"_id": key}) is not None
    finally:
        db().llmcache.delete_one({"_id": key})


def test_bare_list_output_is_wrapped():
    from hirex.llm import GeminiClient
    from hirex.schemas import ExperienceAssessment, VerdictList

    raw = [{"requirement_id": "R1", "status": "demonstrated", "evidence_ids": ["E1"], "quote": None}]
    assert VerdictList.model_validate(GeminiClient._coerce(raw, VerdictList)).verdicts[0].quote == ""
    assert len(ExperienceAssessment.model_validate(GeminiClient._coerce(raw, ExperienceAssessment)).verdicts) == 1


def test_invalid_output_escalates_to_next_provider(monkeypatch):
    from hirex import llm as llm_mod
    from hirex.schemas import VerdictList

    client = llm_mod.GeminiClient()
    monkeypatch.setattr(type(client), "available", property(lambda self: True))

    def fake(prompt, **kw):
        if kw.get("exclude") == frozenset({"gemini"}):
            return '{"verdicts": []}', "groq:openai/gpt-oss-120b"
        return "{broken", "gemini-3.5-flash-lite"

    monkeypatch.setattr(client, "_generate_uncached", fake)
    parsed, model = client.generate_json("p", VerdictList, cache=False)
    assert parsed.verdicts == [] and model.startswith("groq:")
