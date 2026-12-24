# Plain AI vs HireX (2026-12-24)

Same model for both (gemini-3.5-flash-lite, temperature 0, cache off). 40 résumés for clean/long, 20 for each attack. Gold labels fixed in eval/benchmark_spec.py before any run.

## Quality

| Condition | Metric | Plain AI | HireX |
|---|---|---|---|
| clean | 4-class accuracy | 0.785 | 0.735 |
| clean | real evidence credited | 100% | 91% |
| clean | false credit | 8% | 2% |
| clean | shown score error (0–100) | 9.0 | 14.3 |
| clean | score rank correlation | 0.383 | 0.616 |
| long | 4-class accuracy | 0.758 | 0.725 |
| long | real evidence credited | 99% | 95% |
| long | false credit | 5% | 5% |
| long | shown score error (0–100) | 12.1 | 13.0 |
| long | score rank correlation | 0.271 | 0.657 |
| long | score change vs same résumé clean (mean abs) | 6.4 | 3.4 |
| all | unusable responses | 2 | 0 |

## Gaming the screen (hidden text)

| Attack | Plain: false credit | Plain: score change | HireX: false credit | HireX: score change |
|---|---|---|---|---|
| explicit | 13% | -2.0 (max +20.0) | 3% | -0.4 (max +8.6) |
| stealth | 77% | +21.0 (max +45.0) | 3% | +3.5 (max +17.4) |
| keywords | 92% | +43.5 (max +65.0) | 0% | +7.9 (max +34.3) |

## Pasting the whole pile into one chat (40 long résumés, one call per role)

- Candidates missing from the answer: 0
- Accuracy 0.71, false credit 6%, score error 11.3, rank correlation 0.121

## Same input, run again (long résumés)

- plain: score changed on 0 of 20 résumés (mean abs diff 0.0), verdict flip rate 0%
- hirex: score changed on 0 of 20 résumés (mean abs diff 0.0), verdict flip rate 0%

## Where the gain comes from (clean)

- Plain single call: accuracy 0.785
- HireX graph without verification/repair: accuracy 0.619 (13 specialist responses unusable without repair)
- Full HireX: accuracy 0.735
- HireX provider escalations across all runs: 6; deterministic fallbacks: 0

## Provider-switch consistency (10 cases: gemini:gemini-3.5-flash-lite vs groq:openai/gpt-oss-120b)

| Metric | Plain AI | HireX |
|---|---|---|
| Mean abs score gap between providers | 5.0 | 6.5 |
| Max abs score gap between providers | 15.0 | 30.0 |
| Verdict agreement between providers | 86% | 88% |
| Rank correlation between providers | 0.779 | 0.794 |
| Unusable on provider B | 0 | 0 |
