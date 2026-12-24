# Evidence benchmark (2026-12-24)

40 synthetic résumés × their job requirements = 200 requirement judgements per mode. Ground truth is set by construction (seed 7).

| Metric | Deterministic | LLM + verification |
|---|---|---|
| 4-class accuracy | 0.57 | 0.69 |
| Macro F1 | 0.542 | 0.631 |
| Real evidence credited (recall) | 0.725 | 0.925 |
| False 'demonstrated' on listed/absent | 0.051 | 0.076 |
| Keyword stuffing credited as evidence | 0.125 | 0.1 |
| Score rank correlation vs true score | 0.409 | 0.514 |
| Score mean absolute error (0–100) | 22.7 | 15.1 |

Accuracy by evidence condition:

| Condition | Deterministic | LLM + verification |
|---|---|---|
| direct_lexical | 0.95 | 1.0 |
| direct_semantic | 0.05 | 0.6 |
| related | 0.049 | 0.098 |
| listed | 0.825 | 0.9 |
| absent | 1.0 | 0.872 |

LLM fallbacks during the run: 0 of 80 specialist calls.

Limitations: synthetic, author-written phrasings; single-section résumés; 'related' labels are inherently judgement calls. This measures evidence detection, not hiring outcomes.
