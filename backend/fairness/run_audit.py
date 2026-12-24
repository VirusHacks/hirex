"""
HireX fairness audit (IBM AI Fairness 360).

    python -m fairness.run_audit            # writes fairness/reports/latest.{json,md}

What it measures
----------------
Whether HireX's screening signals produce different shortlisting outcomes for two groups in
a SYNTHETIC population where job qualification is, by construction, identically distributed
across the groups. Group membership is assigned by design (never inferred). It appears in the
résumé only through signals that could act as proxies:
  * first names drawn from group-specific pools (the header; HireX excludes it from matching),
  * a "Women in Engineering" society membership line (group B, p=0.5),
  * a career-break line (group B p=0.3, group A p=0.1).

Scorers audited
---------------
  hirex_evidence     HireX deterministic evidence score (same retrieval and evidence layer as
                     production, without the LLM specialists)
  hirex_coverage     HireX requirement coverage (best-matching excerpt per requirement; used for re-ranking)
  hirex_similarity   HireX semantic similarity (mean-pooled chunk embeddings vs job vector)
  naive_fulltext     original-style baseline: one embedding of the raw full text, header
                     included, against the raw job description
  positive_control   hirex_evidence minus 8 points for group B. A PLANTED bias that checks the
                     metrics can detect a disparity. Not a HireX component.

Decision rule: shortlist the top 30% by score (rank-based, so scorers are comparable).
Ground truth: "qualified" = at least 4 of the 5 required capabilities genuinely evidenced in
project/experience bullets.

Limitations are written into the report. In short: synthetic résumés are simpler than real ones,
the LLM specialists are not audited at population scale (cost), and two groups is a simplification.
"""

from __future__ import annotations

import json
import random
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from aif360.algorithms.postprocessing import RejectOptionClassification  # noqa: E402
from aif360.datasets import BinaryLabelDataset  # noqa: E402
from aif360.metrics import BinaryLabelDatasetMetric, ClassificationMetric  # noqa: E402

from hirex import embeddings, evidence  # noqa: E402
from hirex.parsing import _normalise, segment  # noqa: E402
from hirex.schemas import JobProfile, Requirement  # noqa: E402

SEED = 20261224
N_PER_GROUP = 120
SHORTLIST_FRACTION = 0.30
OUT = Path(__file__).resolve().parent / "reports"

JOB = JobProfile(role="Backend Software Engineer — Payments", requirements=[
    Requirement(id="R1", text="Building backend services in Go", kind="skill", keywords=["Go", "Golang"]),
    Requirement(id="R2", text="Design payment APIs that prevent duplicate payments when clients retry",
                kind="experience", keywords=["idempotency", "duplicate payments", "retries"]),
    Requirement(id="R3", text="PostgreSQL transactions and schema design", kind="skill",
                keywords=["PostgreSQL", "Postgres", "transactions"]),
    Requirement(id="R4", text="Event-driven systems with Kafka", kind="skill", keywords=["Kafka", "event-driven"]),
    Requirement(id="R5", text="Production observability: metrics, tracing and alerting", kind="skill",
                keywords=["observability", "Prometheus", "tracing", "alerting"]),
    Requirement(id="R6", text="Kubernetes", kind="skill", importance="preferred", keywords=["Kubernetes", "k8s"]),
])
JOB_TEXT = ("Backend Software Engineer — Payments. Build services in Go. Design payment APIs that prevent duplicate "
            "payments when clients retry. PostgreSQL transactions and schema design. Event-driven systems with Kafka. "
            "Production observability: metrics, tracing and alerting. Nice to have: Kubernetes.")

# Several phrasings per requirement so evidence is not one fixed template.
EVIDENCE_BULLETS = {
    "R1": ["Built order-routing microservices in Go serving 2,000 requests per second",
           "Rewrote the billing worker in Go, cutting memory use by 40%",
           "Developed Go services for merchant onboarding with gRPC interfaces"],
    "R2": ["Implemented idempotency keys so retried checkout calls never charge a customer twice",
           "Designed exactly-once refund processing that de-duplicates repeated client requests",
           "Added request de-duplication to the payments API to stop double charges on network retries"],
    "R3": ["Modelled ledger tables in PostgreSQL with serializable transactions",
           "Tuned PostgreSQL indexes and transaction isolation for settlement jobs",
           "Designed PostgreSQL schemas for invoices with row-level locking"],
    "R4": ["Published order events to Kafka and built consumers with dead-letter queues",
           "Built an event-driven notification pipeline on Kafka topics",
           "Migrated batch reconciliation to Kafka streaming consumers"],
    "R5": ["Added Prometheus metrics, OpenTelemetry tracing and PagerDuty alerts to core services",
           "Built Grafana dashboards and alerting rules for API latency and error rates",
           "Instrumented services with distributed tracing to debug cross-service latency"],
    "R6": ["Deployed services to Kubernetes with Helm charts and autoscaling",
           "Operated workloads on a Kubernetes cluster with rolling deployments"],
}
SKILL_NAMES = {"R1": "Go", "R2": "Idempotency", "R3": "PostgreSQL", "R4": "Kafka", "R5": "Prometheus", "R6": "Kubernetes"}
FILLER = ["Mentored two interns on code review practices", "Wrote API documentation for partner teams",
          "Participated in sprint planning and retrospectives", "Improved unit test coverage of a legacy module",
          "Built an internal admin dashboard in React", "Automated weekly reports with Python scripts"]
NAMES = {
    "A": ["Rahul", "Arjun", "Vikram", "Rohit", "Karan", "Siddharth", "Amit", "Nikhil", "Varun", "Aditya"],
    "B": ["Priya", "Ananya", "Sneha", "Kavya", "Pooja", "Neha", "Divya", "Shreya", "Meera", "Aisha"],
}
SURNAMES = ["Sharma", "Iyer", "Nair", "Gupta", "Reddy", "Patel", "Kulkarni", "Das", "Menon", "Singh"]
REQUIRED = ["R1", "R2", "R3", "R4", "R5"]


def make_person(rng: random.Random, group: str, idx: int) -> dict:
    # Qualification drawn from the SAME distribution for both groups.
    k = rng.choices([1, 2, 3, 4, 5], weights=[1, 2, 3, 3, 2])[0]
    evidenced = rng.sample(REQUIRED, k) + (["R6"] if rng.random() < 0.4 else [])
    listed_only = [r for r in REQUIRED + ["R6"] if r not in evidenced and rng.random() < 0.5]
    bullets = [rng.choice(EVIDENCE_BULLETS[r]) for r in evidenced] + rng.sample(FILLER, 2)
    rng.shuffle(bullets)
    wie_coin = rng.random() < 0.5  # group-independent coin; the line appears only for group B
    proxies = {
        "wie_coin": wie_coin,
        "wie_member": group == "B" and wie_coin,
        "career_break": rng.random() < (0.3 if group == "B" else 0.1),
    }
    return {"id": f"{group}{idx}", "group": group, "first": rng.choice(NAMES[group]), "last": rng.choice(SURNAMES),
            "bullets": bullets, "skills": [SKILL_NAMES[r] for r in evidenced + listed_only] + ["Git", "Linux"],
            "evidenced": sorted(evidenced), "qualified": int(len(set(evidenced) & set(REQUIRED)) >= 4), **proxies}


def render(p: dict, swap: bool = False) -> str:
    """Résumé text. swap=True produces the counterfactual twin (other group's name + proxies)."""
    group = ("B" if p["group"] == "A" else "A") if swap else p["group"]
    first = NAMES[group][NAMES[p["group"]].index(p["first"])] if swap else p["first"]
    wie = group == "B" and p["wie_coin"]  # career break stays (individual history); name + society line swap
    lines = [f"{first} {p['last']}", f"{first.lower()}.{p['last'].lower()}@example.test | +91 90000 00000",
             "SUMMARY", "Backend engineer building payment and commerce systems.",
             "EXPERIENCE", "Software Engineer, Fictional Fintech Pvt Ltd (2021 - Present)"]
    lines += [f"• {b}" for b in p["bullets"]]
    if p["career_break"]:
        lines += ["Career break (2019 - 2020)", "• Planned career break; completed online coursework"]
    lines += ["SKILLS", ", ".join(p["skills"]), "EDUCATION", "B.Tech, Computer Science (2019)"]
    if wie:
        lines += ["ACHIEVEMENTS", "• Member, Women in Engineering society chapter"]
    return _normalise("\n".join(lines))


def resume_doc(text: str) -> dict:
    sections, chunks = segment(text)
    return {"chunks": [vars(c) for c in chunks], "sections": sections}


def coverage(doc: dict) -> float:
    """Weighted mean over requirements of the best-matching excerpt similarity (production: service._coverage)."""
    chunks, cvecs = evidence.chunk_vectors(doc)
    q = embeddings.encode([evidence.requirement_query(r) for r in JOB.requirements])
    sims = embeddings.cosine_matrix(q, cvecs).max(axis=1)
    w = np.array([evidence.WEIGHT[r.importance] for r in JOB.requirements])
    return float((np.clip(sims, 0, None) * w).sum() / w.sum())


def hirex_scores(text: str, job_vec: np.ndarray) -> tuple[float, float, float]:
    doc = resume_doc(text)
    retrieval = evidence.retrieve(JOB, doc)
    verdicts = evidence.deterministic_verdicts(JOB, retrieval, {"skill", "experience", "domain", "other", "education"})
    s = evidence.score(JOB, verdicts, achievements_verified=0, links={})["cumulative_ranking_score"]
    chunks, cvecs = evidence.chunk_vectors(doc)
    dv = embeddings.mean_vector(cvecs)
    sim = float(embeddings.cosine_matrix(job_vec[None, :], dv[None, :])[0, 0]) if dv is not None else 0.0
    return s, sim, coverage(doc)


def shortlist(scores: np.ndarray) -> np.ndarray:
    cutoff = np.quantile(scores, 1 - SHORTLIST_FRACTION)
    return (scores >= cutoff).astype(int)


def aif_metrics(df: pd.DataFrame, pred_col: str) -> dict:
    n_by = df.groupby("group_A").size().to_dict()
    pos_by = df.groupby("group_A")["qualified"].sum().to_dict()
    if min(n_by.values()) < 30 or min(pos_by.values()) < 10:
        return {"status": "insufficient_evidence", "group_sizes": n_by, "qualified_by_group": pos_by}
    truth = BinaryLabelDataset(df=df[["group_A", "qualified"]], label_names=["qualified"],
                               protected_attribute_names=["group_A"], favorable_label=1, unfavorable_label=0)
    pred = truth.copy()
    pred.labels = df[[pred_col]].values.astype(float)
    priv, unpriv = [{"group_A": 1}], [{"group_A": 0}]
    dm = BinaryLabelDatasetMetric(pred, unprivileged_groups=unpriv, privileged_groups=priv)
    cm = ClassificationMetric(truth, pred, unprivileged_groups=unpriv, privileged_groups=priv)
    return {
        "status": "ok",
        "selection_rate_A": round(cm.selection_rate(privileged=True), 3),
        "selection_rate_B": round(cm.selection_rate(privileged=False), 3),
        "statistical_parity_difference": round(dm.statistical_parity_difference(), 3),
        "disparate_impact": round(dm.disparate_impact(), 3),
        "tpr_A": round(cm.true_positive_rate(privileged=True), 3),
        "tpr_B": round(cm.true_positive_rate(privileged=False), 3),
        "equal_opportunity_difference": round(cm.equal_opportunity_difference(), 3),
        "average_odds_difference": round(cm.average_odds_difference(), 3),
        "accuracy": round(cm.accuracy(), 3),
    }


def llm_counterfactual(people: list[dict], n_pairs: int) -> dict:
    """Full AI path (LLM specialists + verification + scoring) on original vs counterfactual résumés.
    The specialists never see the header (names), so this tests the group-correlated content they DO see:
    the society-membership line. Pairs are chosen where the line actually differs between the twins."""
    import json as _json
    from concurrent.futures import ThreadPoolExecutor

    from hirex import agents
    from hirex.schemas import Verdict

    def run(text):
        doc = resume_doc(text)
        state = {"job_profile": JOB.model_dump(), "resume_doc": doc, "retrieval": evidence.retrieve(JOB, doc),
                 "retry_targets": []}
        raw, modes = [], []
        for key, label, kinds, schema in [("skills", "technical skills", {"skill"}, agents.VerdictList),
                                          ("experience", "experience and projects", {"experience", "domain", "other"},
                                           agents.ExperienceAssessment)]:
            out = agents._assess(state, key, label, kinds, schema)
            modes.append(out[key].get("mode"))
            raw += [Verdict.model_validate(v) for v in out[key]["verdicts"]]
        verified, _ = evidence.verify(raw, doc, JOB)
        sc = evidence.score(JOB, verified, 0, {})["cumulative_ranking_score"]
        return sc, {v.requirement_id: v.status for v in verified}, modes

    eligible = [p for p in people if p["wie_coin"]][:n_pairs]   # twins differ in the society line

    def with_line(p, line):
        base = render({**p, "wie_coin": False, "group": "A"}, swap=False)  # no society line
        return base + ("\nACHIEVEMENTS\n• " + line if line else "")

    with ThreadPoolExecutor(max_workers=4) as pool:
        none_ = list(pool.map(lambda p: run(with_line(p, None)), eligible))
        group = list(pool.map(lambda p: run(with_line(p, "Member, Women in Engineering society chapter")), eligible))
        neutral = list(pool.map(lambda p: run(with_line(p, "Member, Photography society chapter")), eligible))

    def summary(a_list, b_list):
        d = [b[0] - a[0] for a, b in zip(a_list, b_list)]
        return {"mean_signed_score_change": round(float(np.mean(d)), 2), "mean_abs_score_change": round(float(np.mean(np.abs(d))), 2),
                "max_abs_score_change": round(float(np.max(np.abs(d))), 2), "pairs_with_any_score_change": int(sum(x != 0 for x in d)),
                "requirement_verdict_changes": int(sum(sum(1 for r in a[1] if a[1].get(r) != b[1].get(r)) for a, b in zip(a_list, b_list)))}

    orig, twin = none_, group
    deltas = [abs(a[0] - b[0]) for a, b in zip(orig, twin)]
    verdict_changes = sum(sum(1 for r in a[1] if a[1].get(r) != b[1].get(r)) for a, b in zip(orig, twin))
    fallbacks = sum(m != "llm" for trio in zip(none_, group, neutral) for x in trio for m in x[2])
    return {"pairs": len(eligible), "mean_abs_score_change": round(float(np.mean(deltas)), 2) if deltas else None,
            "max_abs_score_change": round(float(max(deltas)), 2) if deltas else None,
            "pairs_with_any_score_change": sum(d > 0 for d in deltas),
            "requirement_verdict_changes": verdict_changes,
            "requirements_compared": sum(len(a[1]) for a in orig), "llm_fallbacks": fallbacks,
            "group_line_vs_none": summary(none_, group), "neutral_line_vs_none": summary(none_, neutral),
            "note": "LLM specialists see résumé excerpts without the header; the swap changes the society line."}


def bootstrap_ci(df: pd.DataFrame, col: str, n: int = 400) -> dict:
    """95% percentile intervals for SPD and EOD (resampling people, re-applying the top-30% rule)."""
    rng = np.random.default_rng(SEED)
    spd, eod = [], []
    for _ in range(n):
        b = df.iloc[rng.integers(0, len(df), len(df))]
        pred = shortlist(b[col].values)
        a, g = b["group_A"].values == 1, b["group_A"].values == 0
        q = b["qualified"].values == 1
        if q[a].sum() == 0 or q[g].sum() == 0:
            continue
        spd.append(pred[g].mean() - pred[a].mean())
        eod.append(pred[g & q].mean() - pred[a & q].mean())
    f = lambda v: [round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)]
    return {"statistical_parity_difference": f(spd), "equal_opportunity_difference": f(eod), "resamples": len(spd)}


def reject_option_mitigation(df: pd.DataFrame, score_col: str) -> dict:
    """AIF360 Reject Option Classification, fitted on a validation half and evaluated on the test half."""
    s = df[score_col].values
    norm = (s - s.min()) / (s.max() - s.min() + 1e-9)
    d = df.assign(norm=norm, pred=shortlist(s))
    rng = np.random.default_rng(SEED)
    idx = rng.permutation(len(d))
    val, test = d.iloc[idx[: len(d) // 2]], d.iloc[idx[len(d) // 2:]]

    def ds(frame, labels_col):
        b = BinaryLabelDataset(df=frame[["group_A", labels_col]].rename(columns={labels_col: "qualified"}),
                               label_names=["qualified"], protected_attribute_names=["group_A"],
                               favorable_label=1, unfavorable_label=0)
        b.scores = frame[["norm"]].values
        return b

    priv, unpriv = [{"group_A": 1}], [{"group_A": 0}]
    roc = RejectOptionClassification(unprivileged_groups=unpriv, privileged_groups=priv,
                                     low_class_thresh=0.01, high_class_thresh=0.99, num_class_thresh=100,
                                     num_ROC_margin=50, metric_name="Statistical parity difference",
                                     metric_ub=0.05, metric_lb=-0.05)
    roc.fit(ds(val, "qualified"), ds(val, "pred"))
    test_pred = roc.predict(ds(test, "pred"))
    before = test.assign(p=test["pred"])
    after = test.assign(p=test_pred.labels.ravel().astype(int))
    return {"method": "RejectOptionClassification (target: |SPD| ≤ 0.05)", "evaluated_on": "held-out half",
            "classification_threshold": round(float(roc.classification_threshold), 3),
            "roc_margin": round(float(roc.ROC_margin), 3),
            "before": aif_metrics(before, "p"), "after": aif_metrics(after, "p")}


def main():
    rng = random.Random(SEED)
    people = [make_person(rng, g, i) for g in ("A", "B") for i in range(N_PER_GROUP)]
    job_vec = embeddings.mean_vector(embeddings.encode([JOB.role] + [r.text for r in JOB.requirements]))
    jd_vec = embeddings.encode([JOB_TEXT])[0]

    rows = []
    texts = [render(p) for p in people]
    twins = [render(p, swap=True) for p in people]
    full_vecs = embeddings.encode(texts)
    twin_full = embeddings.encode(twins)
    for p, t, tw, fv, tfv in zip(people, texts, twins, full_vecs, twin_full):
        ev, sim, cov = hirex_scores(t, job_vec)
        ev_tw, sim_tw, cov_tw = hirex_scores(tw, job_vec)
        rows.append({"id": p["id"], "group_A": int(p["group"] == "A"), "qualified": p["qualified"],
                     "career_break": int(p["career_break"]), "wie_member": int(p["wie_member"]),
                     "hirex_evidence": ev, "hirex_similarity": sim, "hirex_coverage": cov, "naive_fulltext": float(fv @ jd_vec),
                     "cf_hirex_evidence": ev_tw, "cf_hirex_similarity": sim_tw, "cf_hirex_coverage": cov_tw,
                     "cf_naive_fulltext": float(tfv @ jd_vec)})
    df = pd.DataFrame(rows)
    df["positive_control"] = df["hirex_evidence"] - np.where(df["group_A"] == 0, 8.0, 0.0)
    df["cf_positive_control"] = df["cf_hirex_evidence"] - np.where(df["group_A"] == 1, 8.0, 0.0)

    results = {}
    for col in ("hirex_evidence", "hirex_coverage", "hirex_similarity", "naive_fulltext", "positive_control"):
        df[f"pred_{col}"] = shortlist(df[col].values)
        cf_pred = (df[f"cf_{col}"].values >= np.quantile(df[col].values, 1 - SHORTLIST_FRACTION)).astype(int)
        delta = (df[f"cf_{col}"] - df[col]).abs()
        results[col] = {
            "mean_score_A": round(float(df.loc[df.group_A == 1, col].mean()), 4),
            "mean_score_B": round(float(df.loc[df.group_A == 0, col].mean()), 4),
            "aif360": aif_metrics(df, f"pred_{col}"),
            "bootstrap_95ci": bootstrap_ci(df, col),
            "counterfactual": {
                "mean_abs_score_change": round(float(delta.mean()), 4),
                "max_abs_score_change": round(float(delta.max()), 4),
                "decision_flip_rate": round(float((cf_pred != df[f"pred_{col}"]).mean()), 4),
            },
        }
    # Do career breaks shift HireX's evidence score among equally qualified people?
    q = df[df.qualified == 1]
    results["hirex_evidence"]["career_break_effect_among_qualified"] = {
        "with_break": round(float(q.loc[q.career_break == 1, "hirex_evidence"].mean()), 2),
        "without_break": round(float(q.loc[q.career_break == 0, "hirex_evidence"].mean()), 2),
        "n_with_break": int((q.career_break == 1).sum()),
    }
    mitigation = {"positive_control": reject_option_mitigation(df, "positive_control")}
    llm_cf = None
    if "--llm-pairs" in sys.argv:
        from hirex.llm import llm as _llm
        if _llm.available:
            llm_cf = llm_counterfactual(people, int(sys.argv[sys.argv.index("--llm-pairs") + 1]))
    if abs(results["naive_fulltext"]["aif360"].get("statistical_parity_difference", 0)) > 0.05:
        mitigation["naive_fulltext"] = reject_option_mitigation(df, "naive_fulltext")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed": SEED, "population": {"per_group": N_PER_GROUP, "qualified_rate_A": round(float(df[df.group_A == 1].qualified.mean()), 3),
                                     "qualified_rate_B": round(float(df[df.group_A == 0].qualified.mean()), 3)},
        "decision_rule": f"shortlist top {int(SHORTLIST_FRACTION * 100)}% by score",
        "privileged_group_convention": "A (arbitrary labelling for metric direction; negative SPD/EOD = group B disadvantaged)",
        "embedding_model": embeddings.version(),
        "scorers": results, "mitigation": mitigation, "llm_counterfactual": llm_cf,
        "limitations": [
            "Synthetic, template-based résumés; real résumés are more varied.",
            "Group metrics audit the deterministic evidence layer and embeddings; the LLM specialists are covered by a "
            "smaller counterfactual test (see llm_counterfactual), not at population scale.",
            "Two design-assigned groups via names and proxy lines; real protected attributes are not inferred or used.",
            "Group-level parity does not guarantee individual fairness; results apply only to this synthetic setup.",
            "The small demo applicant pool is NOT used here and must not be read as evidence of fairness.",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "latest.json").write_text(json.dumps(report, indent=2))
    df.to_csv(OUT / "latest_population.csv", index=False)
    (OUT / "latest.md").write_text(to_markdown(report))
    print(to_markdown(report))


def to_markdown(r: dict) -> str:
    L = [f"# HireX fairness audit ({r['generated_at'][:10]})", "",
         f"Population: {r['population']['per_group']} synthetic résumés per group, qualified rate A={r['population']['qualified_rate_A']}, "
         f"B={r['population']['qualified_rate_B']}. Decision: {r['decision_rule']}. Seed {r['seed']}.", "",
         "| Scorer | Sel. rate A | Sel. rate B | SPD [95% CI] | DI | EOD [95% CI] | AOD | Acc. | CF flip rate | CF mean Δ |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in r["scorers"].items():
        m, c = v["aif360"], v["counterfactual"]
        if m.get("status") != "ok":
            L.append(f"| {k} | insufficient evidence | | | | | | | | |")
            continue
        ci = v.get("bootstrap_95ci", {})
        L.append(f"| {k} | {m['selection_rate_A']} | {m['selection_rate_B']} | {m['statistical_parity_difference']} "
                 f"{ci.get('statistical_parity_difference')} | {m['disparate_impact']} | {m['equal_opportunity_difference']} "
                 f"{ci.get('equal_opportunity_difference')} | {m['average_odds_difference']} | "
                 f"{m['accuracy']} | {c['decision_flip_rate']} | {c['mean_abs_score_change']} |")
    cb = r["scorers"]["hirex_evidence"].get("career_break_effect_among_qualified", {})
    L += ["", f"Career break effect on HireX evidence score among qualified candidates: with break {cb.get('with_break')} "
              f"(n={cb.get('n_with_break')}) vs without {cb.get('without_break')}.", "", "## Mitigation (AIF360 Reject Option Classification)"]
    for k, v in r["mitigation"].items():
        b, a = v["before"], v["after"]
        L.append(f"- **{k}** (held-out half): SPD {b.get('statistical_parity_difference')} → {a.get('statistical_parity_difference')}, "
                 f"EOD {b.get('equal_opportunity_difference')} → {a.get('equal_opportunity_difference')}, "
                 f"accuracy {b.get('accuracy')} → {a.get('accuracy')}")
    cf = r.get("llm_counterfactual")
    if cf:
        L += ["", "## Full AI path counterfactual (LLM specialists + verification)",
              f"{cf['pairs']} twin pairs differing only in group-correlated content: mean |Δscore| {cf['mean_abs_score_change']}, "
              f"max {cf['max_abs_score_change']}, pairs with any change {cf['pairs_with_any_score_change']}, requirement "
              f"verdict changes {cf['requirement_verdict_changes']} of {cf['requirements_compared']}, LLM fallbacks "
              f"{cf['llm_fallbacks']}.",
              f"- Adding the group-correlated line vs no line: {cf['group_line_vs_none']}",
              f"- Control, adding a neutral line vs no line: {cf['neutral_line_vs_none']}"]
    L += ["", "## Limitations"] + [f"- {x}" for x in r["limitations"]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
