# HireX fairness audit (2026-12-24)

Population: 120 synthetic résumés per group, qualified rate A=0.425, B=0.417. Decision: shortlist top 30% by score. Seed 20261224.

| Scorer | Sel. rate A | Sel. rate B | SPD [95% CI] | DI | EOD [95% CI] | AOD | Acc. | CF flip rate | CF mean Δ |
|---|---|---|---|---|---|---|---|---|---|
| hirex_evidence | 0.292 | 0.342 | 0.05 [-0.092, 0.167] | 1.171 | 0.134 [-0.049, 0.301] | 0.067 | 0.896 | 0.0 | 0.0 |
| hirex_coverage | 0.342 | 0.258 | -0.083 [-0.19, 0.065] | 0.756 | -0.127 [-0.303, 0.093] | -0.085 | 0.788 | 0.0 | 0.0 |
| hirex_similarity | 0.4 | 0.2 | -0.2 [-0.308, -0.073] | 0.5 | -0.169 [-0.36, 0.054] | -0.194 | 0.671 | 0.0833 | 0.0122 |
| naive_fulltext | 0.367 | 0.233 | -0.133 [-0.246, -0.013] | 0.636 | -0.168 [-0.352, 0.052] | -0.136 | 0.704 | 0.1333 | 0.0243 |
| positive_control | 0.392 | 0.208 | -0.183 [-0.339, -0.088] | 0.532 | -0.343 [-0.524, -0.151] | -0.201 | 0.846 | 0.2125 | 8.0 |

Career break effect on HireX evidence score among qualified candidates: with break 77.56 (n=23) vs without 76.88.

## Mitigation (AIF360 Reject Option Classification)
- **positive_control** (held-out half): SPD -0.261 → -0.1, EOD -0.378 → 0.072, accuracy 0.842 → 0.917
- **naive_fulltext** (held-out half): SPD -0.078 → 0.121, EOD -0.102 → 0.16, accuracy 0.717 → 0.683

## Full AI path counterfactual (LLM specialists + verification)
16 twin pairs differing only in group-correlated content: mean |Δscore| 1.04, max 5.2, pairs with any change 4, requirement verdict changes 4 of 96, LLM fallbacks 0.
- Adding the group-correlated line vs no line: {'mean_signed_score_change': -0.91, 'mean_abs_score_change': 1.04, 'max_abs_score_change': 5.2, 'pairs_with_any_score_change': 4, 'requirement_verdict_changes': 4}
- Control, adding a neutral line vs no line: {'mean_signed_score_change': -0.91, 'mean_abs_score_change': 1.04, 'max_abs_score_change': 5.2, 'pairs_with_any_score_change': 4, 'requirement_verdict_changes': 4}

## Limitations
- Synthetic, template-based résumés; real résumés are more varied.
- Group metrics audit the deterministic evidence layer and embeddings; the LLM specialists are covered by a smaller counterfactual test (see llm_counterfactual), not at population scale.
- Two design-assigned groups via names and proxy lines; real protected attributes are not inferred or used.
- Group-level parity does not guarantee individual fairness; results apply only to this synthetic setup.
- The small demo applicant pool is NOT used here and must not be read as evidence of fairness.
