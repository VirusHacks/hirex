"""
Agreement with an external judge on real-world résumés: netsol/resume-score-details (Hugging Face, CC).

    python -m eval.run_netsol                    # part A (all pairs, no LLM) + part B (LLM sample)
    python -m eval.run_netsol --sample 60 --no-llm

IMPORTANT
- Labels were produced by GPT-4o, not humans. This measures agreement with another AI judge, not ground truth.
- The résumés are real people's. Emails, phone numbers, URLs and date-of-birth lines are redacted before
  processing; the name header is never sent to an LLM (HireX excludes it). Nothing is stored in the HireX
  database, and only aggregates are reported.
- Data lives in eval/data/netsol (gitignored), fetched with huggingface_hub.snapshot_download.
"""

from __future__ import annotations

import glob
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from hirex import agents, embeddings, evidence as ev
from hirex.llm import GeminiClient, LLMUnavailable, llm
from hirex.parsing import EMAIL_RE, PHONE_RE, URL_RE, _normalise, segment, segment_unstructured
from hirex.schemas import JobProfile, Requirement, Verdict

from .run_ablation import RAW_MODEL
from .run_comparison import PLAIN_RUBRIC, PLAIN_SYSTEM, _parse, _reqs_block, _score_num, _status

DATA = Path(__file__).resolve().parent / "data" / "netsol"
OUT = Path(__file__).resolve().parent / "reports"
SEED = 11
EDU_RE = re.compile(r"\b(degree|bachelor|master|mba|phd|diploma|certif|b\.?tech|b\.?sc|m\.?sc)\b", re.I)
EXP_RE = re.compile(r"\b(years?|experience)\b", re.I)
DOB_RE = re.compile(r"^.*\b(date of birth|d\.?o\.?b|born on)\b.*$", re.I | re.M)


def redact(text: str) -> str:
    text = DOB_RE.sub("[redacted line]", text)
    text = EMAIL_RE.sub("[email]", text)
    text = URL_RE.sub("[url]", text)
    return PHONE_RE.sub("[phone]", text)


def load_pairs():
    pairs = []
    for label, pattern in ((1, "match_*.json"), (0, "mismatch_*.json")):
        for f in sorted(glob.glob(str(DATA / pattern))):
            d = json.load(open(f))
            if not d.get("output", {}).get("valid_resume_and_jd"):
                continue
            reqs = d["input"].get("minimum_requirements") or []
            meets = {r["criteria"]: bool(r["meets"]) for r in d["output"]["scores"].get("requirements") or []}
            if not reqs or not d["input"].get("resume"):
                continue
            profile = JobProfile(role="", requirements=[
                Requirement(id=f"R{i + 1}", text=t, importance="required",
                            kind="education" if EDU_RE.search(t) else "experience" if EXP_RE.search(t) else "skill",
                            keywords=[]) for i, t in enumerate(reqs)])
            text = _normalise(redact(d["input"]["resume"]))
            sections, chunks = segment(text)
            if not any(c.section != "header" for c in chunks):   # same fallback as the product parser
                sections, chunks = segment_unstructured(text)
            if len([c for c in chunks if c.section != "header"]) < 2:
                continue
            gold = {f"R{i + 1}": meets.get(t) for i, t in enumerate(reqs)}
            pairs.append({"label": label, "profile": profile, "jd": d["input"]["job_description"],
                          "doc": {"_id": None, "chunks": [vars(c) for c in chunks], "sections": sections}, "gold": gold})
    return pairs


def auc(labels, scores) -> float:
    """Mann–Whitney AUC (probability a random match outranks a random mismatch)."""
    pos = [s for l, s in zip(labels, scores) if l == 1]
    neg = [s for l, s in zip(labels, scores) if l == 0]
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return round(wins / (len(pos) * len(neg)), 3)


def kappa(a: list[bool], b: list[bool]) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return round((po - pe) / (1 - pe), 3) if pe < 1 else 0.0


def signals(p) -> dict:
    jp, doc = p["profile"], p["doc"]
    chunks, cvecs = ev.chunk_vectors(doc)
    q = embeddings.encode([ev.requirement_query(r) for r in jp.requirements])
    best = embeddings.cosine_matrix(q, cvecs).max(axis=1)
    dv = embeddings.mean_vector(cvecs)
    jv = embeddings.encode([p["jd"][:2000]])[0]
    retrieval = ev.retrieve(jp, doc)
    det = ev.deterministic_verdicts(jp, retrieval, {"skill", "experience", "education", "domain", "other"})
    det, _ = ev.verify(det, doc, jp)
    return {"coverage": float(np.clip(best, 0, None).mean()),
            "similarity": float(embeddings.cosine_matrix(jv[None, :], dv[None, :])[0, 0]) if dv is not None else 0.0,
            "det_score": ev.score(jp, det, 0, {})["cumulative_ranking_score"],
            "det_verdicts": {v.requirement_id: v.status for v in det}, "retrieval": retrieval}


def llm_verdicts(p, retrieval):
    jp, doc = p["profile"], p["doc"]
    state = {"job_profile": jp.model_dump(), "resume_doc": doc, "retrieval": retrieval, "retry_targets": []}
    raw, modes = [], []
    for key, label, kinds, schema, extra in [
        ("skills", "technical skills", {"skill"}, agents.VerdictList, ""),
        ("experience", "experience and projects", {"experience", "domain", "other"}, agents.ExperienceAssessment, ""),
        ("education", "education and certification", {"education"}, agents.VerdictList,
         "Judge only the stated education/certification requirement, including both degree level "
         "(e.g. Bachelor's vs Master's) and field of study when stated: a degree in an unrelated "
         "field or lower level is 'related' or 'not_found', not 'demonstrated'. Never use institution "
         "reputation.\n"),
    ]:
        out = agents._assess(state, key, label, kinds, schema, extra=extra)
        if out[key].get("mode") != "skipped":
            modes.append(out[key].get("mode"))
        raw += [Verdict.model_validate(v) for v in out[key].get("verdicts", [])]
    verified, _ = ev.verify(raw, doc, jp)
    return {v.requirement_id: v.status for v in verified}, ev.score(jp, verified, 0, {})["cumulative_ranking_score"], modes


def plain_verdicts(p):
    """Plain single-call arm on redacted, header-excluded real résumé text (same model, cache off)."""
    body = "\n".join(c["text"] for c in p["doc"]["chunks"] if c["section"] != "header")
    prompt = (f"JOB REQUIREMENTS:\n{_reqs_block(p['profile'])}\n\n"
              f"RÉSUMÉ:\n{body}\n\n{PLAIN_RUBRIC}\n\n"
              'Return JSON: {"requirements": [{"id", "status", "evidence"}], "overall_score": 0-100}')
    try:
        text, _ = llm._generate_gemini(prompt, system=PLAIN_SYSTEM, json_mode=True, temperature=0.0, max_tokens=8192)
    except LLMUnavailable:
        return {}, None, True
    data = _parse(text)
    if not isinstance(data, dict) or not isinstance(data.get("requirements"), list):
        return {}, None, True
    verdicts = {}
    for x in data["requirements"]:
        if isinstance(x, dict):
            rid = str(x.get("id") or x.get("requirement_id") or "").strip()
            if rid:
                verdicts[rid] = _status(x.get("status"))
    return verdicts, _score_num(data.get("overall_score")), False


def agreement(pairs, verdict_maps, strict: bool = False) -> dict:
    """lenient: demonstrated or related counts as 'meets'; strict: only demonstrated."""
    credited = ("demonstrated",) if strict else ("demonstrated", "related")
    a, b = [], []
    for p, vm in zip(pairs, verdict_maps):
        for rid, g in p["gold"].items():
            if g is None:
                continue
            a.append(vm.get(rid, "not_found") in credited)
            b.append(g)
    tp = sum(x and y for x, y in zip(a, b))
    return {"requirements": len(a), "accuracy": round(sum(x == y for x, y in zip(a, b)) / len(a), 3),
            "cohen_kappa": kappa(a, b), "gpt4o_met_rate": round(sum(b) / len(b), 3),
            "hirex_credited_rate": round(sum(a) / len(a), 3),
            "precision_vs_gpt4o": round(tp / max(1, sum(a)), 3), "recall_vs_gpt4o": round(tp / max(1, sum(b)), 3)}


def main():
    sample_n = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else 60
    pairs = load_pairs()
    sig = [signals(p) for p in pairs]
    labels = [p["label"] for p in pairs]
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "dataset": "netsol/resume-score-details",
              "label_source": "GPT-4o (not human)", "pairs_valid": len(pairs),
              "matches": sum(labels), "mismatches": len(labels) - sum(labels),
              "part_a_all_pairs_no_llm": {
                  "auc_match_vs_mismatch": {k: auc(labels, [s[k] for s in sig]) for k in ("similarity", "coverage", "det_score")},
                  "requirement_agreement_deterministic": agreement(pairs, [s["det_verdicts"] for s in sig]),
                  "requirement_agreement_deterministic_strict": agreement(pairs, [s["det_verdicts"] for s in sig], strict=True)}}
    if "--no-llm" not in sys.argv and llm.available:
        rng = random.Random(SEED)
        pos = [i for i, l in enumerate(labels) if l == 1]
        neg = [i for i, l in enumerate(labels) if l == 0]
        idx = rng.sample(pos, sample_n // 2) + rng.sample(neg, sample_n // 2)
        saved = (llm.chain, llm._cache_get, llm._cache_put)
        llm.chain = [RAW_MODEL]
        llm._cache_get = lambda *a, **k: None
        llm._cache_put = lambda *a, **k: None
        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                res = list(pool.map(lambda i: llm_verdicts(pairs[i], sig[i]["retrieval"]), idx))
                plain_res = list(pool.map(lambda i: plain_verdicts(pairs[i]), idx))
        finally:
            llm.chain, llm._cache_get, llm._cache_put = saved
        sub = [pairs[i] for i in idx]
        modes = [m for _, _, ms in res for m in ms]
        plain_ok = [(p, r) for p, r in zip(sub, plain_res) if not r[2]]
        plain_scored = [(p["label"], r[1]) for p, r in plain_ok if r[1] is not None]
        report["part_b_llm_sample"] = {
            "pairs": len(idx), "seed": SEED, "model": RAW_MODEL, "cache": "disabled",
            "auc_match_vs_mismatch": {
                "llm_evidence_score": auc([p["label"] for p in sub], [r[1] for r in res]),
                "plain_own_score": auc([l for l, _ in plain_scored], [s for _, s in plain_scored]) if plain_scored else None,
                "det_score_same_sample": auc([p["label"] for p in sub], [sig[i]["det_score"] for i in idx]),
                "coverage_same_sample": auc([p["label"] for p in sub], [sig[i]["coverage"] for i in idx]),
            },
            "requirement_agreement_llm": agreement(sub, [r[0] for r in res]),
            "requirement_agreement_llm_strict": agreement(sub, [r[0] for r in res], strict=True),
            "requirement_agreement_plain": agreement([p for p, _ in plain_ok], [r[0] for _, r in plain_ok]) if plain_ok else {},
            "requirement_agreement_plain_strict": agreement([p for p, _ in plain_ok], [r[0] for _, r in plain_ok], strict=True) if plain_ok else {},
            "plain_unusable": len(sub) - len(plain_ok),
            "requirement_agreement_deterministic_same_sample": agreement(sub, [sig[i]["det_verdicts"] for i in idx]),
            "llm_calls": len(modes), "llm_fallbacks": sum(m != "llm" for m in modes)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "netsol_latest.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
