# Harness ablation (2026-12-24), 40 cases

| Metric | rules | ai_alone | harness |
|---|---|---|---|
| 4-class accuracy | 0.59 | 0.63 | 0.735 |
| Real evidence credited | 0.725 | 0.762 | 0.912 |
| False 'demonstrated' (listed/absent) | 0.0 | 0.0 | 0.0 |
| Keyword stuffing credited | 0.025 | 0.0 | 0.0 |
| Score error (MAE, 0–100) | 24.3 | 18.6 | 14.3 |
| Score rank correlation | 0.441 | 0.504 | 0.616 |

| Accuracy by condition | rules | ai_alone | harness |
|---|---|---|---|
| direct_lexical | 0.95 | 0.825 | 1.0 |
| direct_semantic | 0.05 | 0.55 | 0.625 |
| related | 0.049 | 0.049 | 0.122 |
| listed | 0.925 | 0.8 | 1.0 |
| absent | 1.0 | 0.949 | 0.949 |

## AI alone, reliability
- Unusable responses: 10 malformed + 0 provider errors of 80 calls (12.5%)
- Claims citing text that fails verification: 0 of 65 (0.0%)
- Verdict flips across 3 identical runs (temperature 0): 3 of 100 requirements (3.0%); résumés whose score changed: 1 of 20

## Harness: identical results on re-run 20/20
