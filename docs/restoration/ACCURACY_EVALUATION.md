# Accuracy evaluation

HireX claims one specific thing: for each job requirement, it detects whether the résumé contains evidence,
of which kind (demonstrated, related, listed only, not found), and cites it. Two complementary evaluations test
that claim. Neither measures hiring outcomes.

## 1. Controlled evidence benchmark (ground truth by construction)
`python -m eval.run_benchmark` (`backend/eval/`). 40 synthetic résumés across 5 roles (payments backend,
frontend, data analyst, ML engineer, DevOps), 200 requirement judgements per mode. A balanced rotation
puts every requirement under every condition:

| Condition | Résumé contains | True label |
|---|---|---|
| direct_lexical | the work, with the requirement's key term | demonstrated |
| direct_semantic | the same work paraphrased **without** the key terms | demonstrated |
| related | adjacent / transferable work | related |
| listed | the skill only in the SKILLS list | listed_only |
| absent | nothing relevant | not_found |

| Metric | Rules only | AI + verification |
|---|---|---|
| 4-class accuracy | 0.57 | **0.69** |
| Macro F1 | 0.54 | **0.63** |
| Real evidence credited (recall) | 0.73 | **0.93** |
| False "demonstrated" on listed or absent | **0.05** | 0.08 |
| Keyword stuffing credited as evidence | 0.13 | **0.10** |
| Score rank correlation with the true score | 0.41 | **0.51** |
| Score mean absolute error (0–100) | 22.7 | **15.1** |

| Accuracy by condition | Rules only | AI + verification |
|---|---|---|
| direct_lexical | 0.95 | **1.00** |
| direct_semantic (paraphrase) | 0.05 | **0.60** (0.85 credited as demonstrated or related) |
| related | 0.05 | 0.10 |
| listed | 0.83 | **0.90** |
| absent | **1.00** | 0.87 |

**Reading:** the AI path finds paraphrased evidence that keyword and embedding rules miss (5% → 60%), while the
verifier keeps invented "demonstrated" verdicts below 8%. Keyword-only skills are rarely credited. **Weakest area:**
transferable skills. Both modes label adjacent work (Celery for a Kafka requirement, Java for Go) as not found. HireX
is conservative here by design; such items become interview clarifications rather than partial credit. One prompt
revision was made after the first run (defining "related" with examples deliberately *not* taken from the
benchmark); both runs are kept (`reports/benchmark_v1_before_prompt_revision.json`).

**Limits:** author-written phrasings; single-employer résumés; some bullets incidentally evidence another
requirement (e.g. "TorchServe" next to a PyTorch requirement), which slightly penalises the measured false-positive rate.

## 2. Agreement with an external judge on real-world résumés
`python -m eval.run_netsol` on **netsol/resume-score-details** (Hugging Face, CC licence): 799 valid résumé–job
pairs (623 "match", 176 "mismatch"). **Labels were produced by GPT-4o, not humans.** The résumés are real people's:
emails, phones, URLs and date-of-birth lines are redacted first, the name header never reaches an LLM, nothing is
stored in HireX, and only aggregates are reported. Data is gitignored (`backend/eval/data/`).

**How consistent are the labels?** GPT-4o's own aggregate score separates its own match and mismatch labels with
**AUC 0.69**. The labels are noisy, so 0.69 is a practical ceiling for any score against them.

| Separating match from mismatch (AUC) | Value |
|---|---|
| Mean-pooled similarity, all 799 pairs | 0.56 |
| Requirement coverage, all pairs | 0.55 |
| Rules-only evidence score, all pairs | 0.53 |
| **AI evidence score, 60-pair stratified sample** | **0.65** |
| Requirement coverage, same sample | 0.69 |

| Per-requirement agreement with GPT-4o "meets" | Accuracy | Cohen's κ | HireX credited | GPT-4o met |
|---|---|---|---|---|
| **AI, strict (demonstrated = meets), 147 reqs** | **0.72** | **0.33** | 0.27 | 0.33 |
| AI, lenient (demonstrated or related), 147 reqs | 0.61 | 0.22 | 0.50 | 0.33 |
| Rules only, lenient, all 2,215 reqs | 0.61 | 0.20 | 0.29 | 0.47 |
| Rules only, strict, all 2,215 reqs | 0.57 | 0.08 | 0.06 | 0.47 |

**Reading:** HireX's "demonstrated" verdicts agree with GPT-4o's judgement 72% of the time (κ 0.33, "fair"),
and the AI evidence score separates GPT-4o's labels nearly as well as GPT-4o's own scores do. Rules-only mode on
real, messy résumés is very conservative: it says "demonstrated" for only 6% of requirements, with 78% precision.

Disagreement is concentrated in two requirement types, found on the AI sample:
- **Years of experience** ("3–5 years in X"): HireX credited 60% against GPT-4o's 20%. **Fix added:** a deterministic
  gate now totals dated roles (overlaps merged) and downgrades "demonstrated" to "related" when the résumé shows fewer
  years than required. Dated roles are parseable in 63% of these real résumés (504 of 799; median 7.0 years).
  The gate changes the score and the strict view, not the lenient one, because it downgrades to "related". Its
  effect on agreement has not been measured separately.
- **Education:** HireX credited 62% against 41%, often crediting a degree in a different field. This is open; it
  needs a field-of-study check.

Soft-skill requirements ("excellent communication") agree only about 53% of the time. HireX requires evidence in
the text, while GPT-4o infers.

**Real-résumé robustness fixes found by this evaluation:** 11% of real résumés had no recognised section headings,
so HireX saw no content. Broader heading matching plus an unstructured-text fallback cut that to 6%, and the
remaining cases are now analysed as body text (flagged, lower parse confidence) instead of being empty.

## What we can and cannot claim
- **Can:** "On a controlled benchmark, HireX credits 93% of real evidence and rarely rewards keyword stuffing. On
  real résumés its 'demonstrated' verdicts agree with GPT-4o's judgement 72% of the time."
- **Cannot:** any accuracy number against human recruiters, hiring outcomes or job performance. That needs a
  human-labelled set (future work: about 200 requirement judgements by two recruiters, with inter-rater agreement).
