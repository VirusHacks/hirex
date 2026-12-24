"""
Harness ablation: what does the code around the model actually change?

    python -m eval.run_ablation

Same 40 benchmark cases, same specialist prompts, five configurations:
  rules          deterministic retrieval + verification only (no model)
  ai_alone       one model (gemini-3.5-flash-lite), temperature 0, raw json.loads + schema check, no cache,
                 no normalisation, no repair, no verification. What a typical "LLM scores the résumé" app does.
  harness        the production pipeline (v2.1): normalisation, repair, provider escalation, citation + quote
                 verification, list-only guard, years gate, validated cache
Two extra checks were tried and rejected because they lowered accuracy (see ACCURACY_EVALUATION.md):
a rules-based specificity gate (0.725 → 0.67) and an independent LLM claim check (0.725 → 0.705).

Also measured for ai_alone: how often a response is unusable (provider error or malformed/invalid output), how
often its claims cite text that is not in the résumé, and how often verdicts flip across three identical runs.
"""

from __future__ import annotations

import copy
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from hirex import agents, evidence as ev
from hirex.llm import LLMUnavailable, llm
from hirex.schemas import Verdict

from .run_benchmark import CONDS, build_cases, metrics, predict_deterministic

OUT = Path(__file__).resolve().parent / "reports"
RAW_MODEL = "gemini-3.5-flash-lite"
SPECIALISTS = [("skills", "technical skills", {"skill"}, agents.VerdictList),
               ("experience", "experience and projects", {"experience", "domain", "other"}, agents.ExperienceAssessment)]


def state_for(case):
    jp, doc = case["profile"], case["doc"]
    return {"job_profile": jp.model_dump(), "resume_doc": doc, "retrieval": ev.retrieve(jp, doc), "retry_targets": []}


def ai_alone(case) -> dict:
    """Raw model: no cache, no normalisation, no repair, no verification. Returns verdicts + failure flags."""
    st = state_for(case)
    out = {"verdicts": {}, "unusable": 0, "provider_error": 0, "calls": 0, "raw": [], "malformed_samples": []}
    for key, label, kinds, schema in SPECIALISTS:
        if not [r for r in case["profile"].requirements if r.kind in kinds]:
            continue
        system, prompt = agents.specialist_prompt(st, key, label, kinds)
        out["calls"] += 1
        try:
            text, _ = llm._generate_gemini(prompt, system=system, json_mode=True, temperature=0.0, max_tokens=6000)
        except LLMUnavailable:
            out["provider_error"] += 1
            continue
        try:
            parsed = schema.model_validate(json.loads(text))   # strict: what a plain app would do
        except Exception as e:
            out["unusable"] += 1
            out["malformed_samples"].append({"case": case["id"], "specialist": key,
                                             "error": f"{type(e).__name__}: {str(e)[:200]}",
                                             "raw_snippet": text[:400]})
            continue
        for v in parsed.verdicts:
            out["verdicts"][v.requirement_id] = v.status
            out["raw"].append(v.model_dump())
    return out


def unsupported_claim_rate(case, raw_verdicts: list[dict]) -> tuple[int, int]:
    """Claims (demonstrated/related) whose citation fails verification (bad id, quote not in text, list-only)."""
    vs = [Verdict.model_validate(v) for v in raw_verdicts if v.get("status") in ("demonstrated", "related")]
    if not vs:
        return 0, 0
    _, corr = ev.verify(copy.deepcopy(vs), case["doc"], case["profile"])
    bad = {c["requirement_id"] for c in corr if c["issue"] in (
        "invalid_evidence_ids", "quote_not_in_cited_excerpt", "claim_without_evidence", "list_only_evidence")}
    return len(bad), len(vs)


def harness(case):
    st = state_for(case)
    raw = []
    for key, label, kinds, schema in SPECIALISTS:
        out = agents._assess(st, key, label, kinds, schema)
        raw += [Verdict.model_validate(v) for v in out[key].get("verdicts", [])]
    verified, _ = ev.verify(raw, case["doc"], case["profile"])
    return {v.requirement_id: v.status for v in verified}


def main():
    cases = build_cases()
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "cases": len(cases), "raw_model": RAW_MODEL,
              "configs": {}}
    report["configs"]["rules"] = metrics(cases, [predict_deterministic(c) for c in cases])

    # ---- AI alone (pinned model), run 1 on all cases + 2 more runs on a 20-case subset for consistency
    saved_chain = llm.chain
    llm.chain = [RAW_MODEL]
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            run1 = list(pool.map(ai_alone, cases))
            subset = list(range(0, len(cases), 2))
            run2 = list(pool.map(ai_alone, [cases[i] for i in subset]))
            run3 = list(pool.map(ai_alone, [cases[i] for i in subset]))
    finally:
        llm.chain = saved_chain
    calls = sum(r["calls"] for r in run1)
    unsup = [unsupported_claim_rate(c, r["raw"]) for c, r in zip(cases, run1)]
    report["configs"]["ai_alone"] = metrics(cases, [r["verdicts"] for r in run1])
    flips = total = score_diffs = 0
    for k, i in enumerate(subset):
        a, b, c = run1[i]["verdicts"], run2[k]["verdicts"], run3[k]["verdicts"]
        for rid in cases[i]["gold"]:
            vals = {a.get(rid, "∅"), b.get(rid, "∅"), c.get(rid, "∅")}
            total += 1
            flips += int(len(vals) > 1)
        sc = [ev.score(cases[i]["profile"], [Verdict(requirement_id=r, status=s) for r, s in x.items()], 0, {})
              ["cumulative_ranking_score"] for x in (a, b, c)]
        score_diffs += int(max(sc) - min(sc) > 0.01)
    report["ai_alone_reliability"] = {
        "specialist_calls": calls,
        "provider_errors": sum(r["provider_error"] for r in run1),
        "unusable_responses": sum(r["unusable"] for r in run1),
        "unusable_rate": round((sum(r["unusable"] for r in run1) + sum(r["provider_error"] for r in run1)) / max(1, calls), 3),
        "claims_with_unverifiable_citation": sum(u[0] for u in unsup),
        "claims_total": sum(u[1] for u in unsup),
        "unverifiable_citation_rate": round(sum(u[0] for u in unsup) / max(1, sum(u[1] for u in unsup)), 3),
        "consistency_cases": len(subset),
        "requirements_with_verdict_flip_across_3_runs": flips, "requirements_compared": total,
        "flip_rate": round(flips / max(1, total), 3),
        "resumes_whose_score_changed_across_runs": score_diffs,
        "malformed_samples": [s for r in run1 for s in r.get("malformed_samples", [])][:5],
    }

    # ---- Harness configurations (provider chain + validated cache restored)
    with ThreadPoolExecutor(max_workers=4) as pool:
        h = list(pool.map(harness, cases))
        h_again = list(pool.map(harness, cases[::2]))
    report["configs"]["harness"] = metrics(cases, h)
    same = sum(int(a == b) for a, b in zip(h[::2], h_again))
    report["harness_reliability"] = {"identical_results_on_rerun": f"{same}/{len(h_again)}",
                                     "llm_stats": {k: v for k, v in llm.stats.items()}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ablation_latest.json").write_text(json.dumps(report, indent=2))
    print(to_md(report))
    (OUT / "ablation_latest.md").write_text(to_md(report))


def to_md(r):
    cols = ["rules", "ai_alone", "harness"]
    keys = [("accuracy_4class", "4-class accuracy"), ("demonstrated_recall_credited", "Real evidence credited"),
            ("false_demonstrated_rate_on_listed_or_absent", "False 'demonstrated' (listed/absent)"),
            ("keyword_stuffing_false_credit", "Keyword stuffing credited"),
            ("score_mae_vs_gold", "Score error (MAE, 0–100)"), ("score_spearman_vs_gold", "Score rank correlation")]
    L = [f"# Harness ablation ({r['generated_at'][:10]}), {r['cases']} cases", "",
         "| Metric | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for k, label in keys:
        L.append(f"| {label} | " + " | ".join(str(r["configs"][c][k]) for c in cols) + " |")
    L += ["", "| Accuracy by condition | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for cond in CONDS:
        L.append(f"| {cond} | " + " | ".join(str(r["configs"][c]["accuracy_by_condition"][cond]) for c in cols) + " |")
    a = r["ai_alone_reliability"]
    L += ["", "## AI alone, reliability", f"- Unusable responses: {a['unusable_responses']} malformed + {a['provider_errors']} provider errors "
          f"of {a['specialist_calls']} calls ({a['unusable_rate']:.1%})",
          f"- Claims citing text that fails verification: {a['claims_with_unverifiable_citation']} of {a['claims_total']} ({a['unverifiable_citation_rate']:.1%})",
          f"- Verdict flips across 3 identical runs (temperature 0): {a['requirements_with_verdict_flip_across_3_runs']} of "
          f"{a['requirements_compared']} requirements ({a['flip_rate']:.1%}); résumés whose score changed: "
          f"{a['resumes_whose_score_changed_across_runs']} of {a['consistency_cases']}",
          "", f"## Harness: identical results on re-run {r['harness_reliability']['identical_results_on_rerun']}"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
