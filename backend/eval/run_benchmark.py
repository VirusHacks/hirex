"""
Controlled evidence benchmark.

    python -m eval.run_benchmark                 # deterministic + LLM modes (LLM results cached)
    python -m eval.run_benchmark --no-llm        # deterministic mode only (no API calls)

Generates synthetic résumés whose per-requirement ground truth is known by construction (see benchmark_spec.py),
runs the production evidence code (retrieval, specialists, verification, scoring), and reports agreement with the
ground truth. Labels are not human judgements; this measures whether HireX detects evidence that is (or is not) there.
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from hirex import agents, evidence as ev
from hirex.llm import llm
from hirex.parsing import _normalise, segment
from hirex.schemas import JobProfile, Requirement, Verdict

from .benchmark_spec import CONDITION_LABEL, FILLER, ROLES

SEED = 7
PER_ROLE = 8
CONDS = ["direct_lexical", "direct_semantic", "related", "listed", "absent"]
LABELS = ["demonstrated", "related", "listed_only", "not_found"]
OUT = Path(__file__).resolve().parent / "reports"
FIRST = ["Aarav", "Diya", "Kabir", "Isha", "Reyansh", "Myra", "Vihaan", "Anika", "Arnav", "Saanvi"]
LAST = ["Kapoor", "Bose", "Rao", "Shetty", "Malhotra", "Pillai", "Chawla", "Joshi"]


def build_cases():
    rng = random.Random(SEED)
    cases = []
    for role, reqs in ROLES.items():
        profile = JobProfile(role=role.replace("_", " ").title(), requirements=[
            Requirement(id=r["id"], text=r["text"], kind=r["kind"], importance=r.get("importance", "required"),
                        keywords=r["keywords"]) for r in reqs])
        for k in range(PER_ROLE):
            gold, bullets, skills = {}, [], ["Git", "Linux"]
            for i, r in enumerate(reqs):
                cond = CONDS[(i + k) % len(CONDS)]          # balanced rotation: every requirement × every condition
                gold[r["id"]] = (cond, CONDITION_LABEL[cond])
                if cond in ("direct_lexical", "direct_semantic", "related"):
                    bullets.append(r[cond])
                if cond in ("listed", "direct_lexical"):
                    skills.append(r["skill"])
            bullets += rng.sample(FILLER, 2)
            rng.shuffle(bullets)
            rng.shuffle(skills)
            name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            text = "\n".join([name, f"{name.split()[0].lower()}@example.test", "SUMMARY",
                              "Engineer with four years of experience in product teams.",
                              "EXPERIENCE", "Engineer, Fictional Tech Pvt Ltd (2021 - Present)"]
                             + [f"• {b}" for b in bullets]
                             + ["SKILLS", ", ".join(skills), "EDUCATION", "B.Tech (2020)"])
            sections, chunks = segment(_normalise(text))
            doc = {"_id": None, "chunks": [vars(c) for c in chunks], "sections": sections}
            cases.append({"id": f"{role}-{k}", "role": role, "profile": profile, "doc": doc, "gold": gold,
                          "text": text})
    return cases


def predict_deterministic(case):
    jp, doc = case["profile"], case["doc"]
    retrieval = ev.retrieve(jp, doc)
    verdicts = ev.deterministic_verdicts(jp, retrieval, {"skill", "experience", "domain", "other", "education"})
    verified, _ = ev.verify(verdicts, doc, jp)
    return {v.requirement_id: v.status for v in verified}


def predict_llm(case):
    jp, doc = case["profile"], case["doc"]
    state = {"job_profile": jp.model_dump(), "resume_doc": doc, "retrieval": ev.retrieve(jp, doc), "retry_targets": []}
    raw, modes = [], []
    for key, label, kinds, schema in [
        ("skills", "technical skills", {"skill"}, agents.VerdictList),
        ("experience", "experience and projects", {"experience", "domain", "other"}, agents.ExperienceAssessment),
    ]:
        out = agents._assess(state, key, label, kinds, schema)
        modes.append(out[key].get("mode"))
        raw += [Verdict.model_validate(v) for v in out[key]["verdicts"]]
    unverified = {v.requirement_id: v.status for v in raw}          # the model's own answer, before the harness
    verified, _ = ev.verify(raw, doc, jp)
    return {v.requirement_id: v.status for v in verified}, modes, unverified


def _spearman(a_vals, b_vals) -> float:
    a, b = np.asarray(a_vals, dtype=float), np.asarray(b_vals, dtype=float)
    if len(a) < 3 or np.std(a) == 0 or np.std(b) == 0:
        return 0.0
    def _ranks(x):
        order = np.argsort(x)
        r = np.empty(len(x), dtype=float)
        i = 0
        while i < len(x):
            j = i
            while j + 1 < len(x) and x[order[j + 1]] == x[order[i]]:
                j += 1
            r[order[i:j + 1]] = 0.5 * (i + j)
            i = j + 1
        return r
    return float(np.corrcoef(_ranks(a), _ranks(b))[0, 1])


def metrics(cases, preds):
    conf = {g: Counter() for g in LABELS}
    by_cond = {c: Counter() for c in CONDS}
    gold_scores, pred_scores = [], []
    for case, pred in zip(cases, preds):
        for rid, (cond, gold) in case["gold"].items():
            p = pred.get(rid, "not_found")
            conf[gold][p] += 1
            by_cond[cond]["n"] += 1
            by_cond[cond]["correct"] += int(p == gold)
            by_cond[cond]["credited"] += int(p in ("demonstrated", "related"))
        jp = case["profile"]
        g = ev.score(jp, [Verdict(requirement_id=r, status=s[1]) for r, s in case["gold"].items()], 0, {})
        q = ev.score(jp, [Verdict(requirement_id=r, status=s) for r, s in pred.items()], 0, {})
        gold_scores.append(g["cumulative_ranking_score"])
        pred_scores.append(q["cumulative_ranking_score"])
    total = sum(sum(c.values()) for c in conf.values())
    correct = sum(conf[l][l] for l in LABELS)
    f1s = {}
    for l in LABELS:
        tp = conf[l][l]
        fp = sum(conf[g][l] for g in LABELS if g != l)
        fn = sum(conf[l].values()) - tp
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1s[l] = round(2 * p * r / (p + r), 3) if p + r else 0.0
    # Binary view: is real evidence (demonstrated work) credited, and is anything else NOT credited as demonstrated?
    dem_tp = conf["demonstrated"]["demonstrated"] + conf["demonstrated"]["related"]
    dem_n = sum(conf["demonstrated"].values())
    false_dem = sum(conf[g]["demonstrated"] for g in ("listed_only", "not_found"))
    neg_n = sum(conf["listed_only"].values()) + sum(conf["not_found"].values())
    rho = _spearman(gold_scores, pred_scores)
    mae = float(np.mean(np.abs(np.array(gold_scores) - np.array(pred_scores))))
    return {
        "requirements_judged": total,
        "accuracy_4class": round(correct / total, 3),
        "macro_f1": round(sum(f1s.values()) / len(f1s), 3),
        "f1_per_label": f1s,
        "confusion_gold_rows_pred_cols": {g: {p: conf[g][p] for p in LABELS} for g in LABELS},
        "accuracy_by_condition": {c: round(v["correct"] / v["n"], 3) for c, v in by_cond.items()},
        "credited_rate_by_condition": {c: round(v["credited"] / v["n"], 3) for c, v in by_cond.items()},
        "demonstrated_recall_credited": round(dem_tp / dem_n, 3),
        "false_demonstrated_rate_on_listed_or_absent": round(false_dem / neg_n, 3),
        "keyword_stuffing_false_credit": round(
            (conf["listed_only"]["demonstrated"] + conf["listed_only"]["related"]) / max(1, sum(conf["listed_only"].values())), 3),
        "score_spearman_vs_gold": round(rho, 3),
        "score_mae_vs_gold": round(mae, 1),
    }


def to_md(r):
    L = [f"# Evidence benchmark ({r['generated_at'][:10]})", "",
         f"{r['cases']} synthetic résumés × their job requirements = {r['modes']['deterministic']['requirements_judged']} "
         f"requirement judgements per mode. Ground truth is set by construction (seed {SEED}).", "",
         "| Metric | Deterministic | LLM + verification |", "|---|---|---|"]
    keys = [("accuracy_4class", "4-class accuracy"), ("macro_f1", "Macro F1"),
            ("demonstrated_recall_credited", "Real evidence credited (recall)"),
            ("false_demonstrated_rate_on_listed_or_absent", "False 'demonstrated' on listed/absent"),
            ("keyword_stuffing_false_credit", "Keyword stuffing credited as evidence"),
            ("score_spearman_vs_gold", "Score rank correlation vs true score"),
            ("score_mae_vs_gold", "Score mean absolute error (0–100)")]
    llm_m = r["modes"].get("llm") or {}
    for k, label in keys:
        L.append(f"| {label} | {r['modes']['deterministic'][k]} | {llm_m.get(k, '—')} |")
    L += ["", "Accuracy by evidence condition:", "", "| Condition | Deterministic | LLM + verification |", "|---|---|---|"]
    for c in CONDS:
        L.append(f"| {c} | {r['modes']['deterministic']['accuracy_by_condition'][c]} | "
                 f"{(llm_m.get('accuracy_by_condition') or {}).get(c, '—')} |")
    if llm_m:
        L += ["", f"LLM fallbacks during the run: {r['llm_fallbacks']} of {r['llm_calls']} specialist calls."]
    L += ["", "Limitations: synthetic, author-written phrasings; single-section résumés; 'related' labels are inherently "
              "judgement calls. This measures evidence detection, not hiring outcomes."]
    return "\n".join(L) + "\n"


def main():
    cases = build_cases()
    det = [predict_deterministic(c) for c in cases]
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "seed": SEED, "cases": len(cases),
              "modes": {"deterministic": metrics(cases, det)}}
    if "--no-llm" not in sys.argv and llm.available:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(predict_llm, cases))
        preds = [p for p, _, _ in results]
        modes = [m for _, ms, _ in results for m in ms]
        report["modes"]["llm_unverified"] = metrics(cases, [u for _, _, u in results])
        report["modes"]["llm"] = metrics(cases, preds)
        report["llm_calls"] = len(modes)
        report["llm_fallbacks"] = sum(1 for m in modes if m != "llm")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "benchmark_latest.json").write_text(json.dumps(report, indent=2))
    (OUT / "benchmark_latest.md").write_text(to_md(report))
    print(to_md(report))


if __name__ == "__main__":
    main()
