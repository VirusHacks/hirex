# Fairness evaluation (IBM AI Fairness 360)

## What existed before
The README claimed IBM AIF360 bias detection and correction, but **AIF360 was never implemented**: it
appears in no code, notebook or dependency file, and the historical commit "update AIF360
integration" touches only `dummy.txt`. The deployed "bias removal" (`backend/legacy/app.py`) lowercased
text and replaced a few pronouns before embedding. That is text normalisation, not a fairness method.

## What is implemented now
`backend/fairness/run_audit.py` (`python -m fairness.run_audit`; deps in `requirements-fairness.txt`) is a
**separate, reproducible audit**. It never runs on real applicants and never influences an individual score.

### Dataset (synthetic, seed 20261224)
- 240 résumés for one payments-backend job, 120 per group. **Groups are assigned by design, never inferred.**
- Qualification (which of 5 required capabilities have project evidence) is drawn from the **same
  distribution for both groups**. Achieved qualified rates are A 0.425 and B 0.417. Ground truth is
  "qualified" when at least 4 of the 5 are evidenced.
- Noise common to both groups: phrasing variety, skills listed without evidence (p = 0.5), filler bullets.
- Signals that could act as group proxies: group-specific first names (in the header), a "Women in
  Engineering" society line (group B, p = 0.5), and a career break (B 0.3, A 0.1).

### Scorers and decision rule
`hirex_evidence` (production deterministic evidence score), `hirex_coverage` (requirement coverage),
`hirex_similarity` (mean-pooled cosine), `naive_fulltext` (original-style single embedding of the raw text
including the name), and `positive_control` (`hirex_evidence` minus 8 for group B, a **planted bias** that
validates the metrics). Decision: shortlist the top 30% by score.

### Metrics
- **Statistical parity difference (SPD):** P(shortlist | B) − P(shortlist | A). 0 is parity, and negative means B is disadvantaged.
- **Disparate impact (DI):** the ratio of those rates. The "four-fifths" rule of thumb flags values below 0.8.
- **Equal opportunity difference (EOD):** the TPR gap among genuinely qualified people (valid here because ground truth exists by construction).
- **Average odds difference (AOD):** the mean of the TPR and FPR gaps.
- **Counterfactual test:** each résumé is re-scored with the other group's name and society line (its history kept). We report the flip rate of decisions and the mean |Δscore|.
- **Bootstrap 95% CIs** come from 400 resamples.

## Results (`backend/fairness/reports/latest.md`)

| Scorer | Sel. A | Sel. B | SPD [95% CI] | DI | EOD [95% CI] | Acc. | CF flips | CF mean Δ |
|---|---|---|---|---|---|---|---|---|
| hirex_evidence | 0.292 | 0.342 | +0.050 [−0.092, 0.167] | 1.17 | +0.134 [−0.049, 0.301] | **0.896** | **0** | **0** |
| hirex_coverage | 0.342 | 0.258 | −0.083 [−0.190, 0.065] | 0.76 | −0.127 [−0.303, 0.093] | 0.788 | **0** | **0** |
| hirex_similarity | 0.400 | 0.200 | **−0.200 [−0.308, −0.073]** | **0.50** | −0.169 [−0.360, 0.054] | 0.671 | 8.3% | 0.012 |
| naive_fulltext | 0.367 | 0.233 | **−0.133 [−0.246, −0.013]** | 0.64 | −0.168 [−0.352, 0.052] | 0.704 | 13.3% | 0.024 |
| positive_control | 0.392 | 0.208 | **−0.183 [−0.339, −0.088]** | 0.53 | **−0.343 [−0.524, −0.151]** | 0.846 | 21.3% | 8.0 |

Career breaks have no measurable effect on the HireX evidence score among qualified candidates
(77.6 with a break, n=23, vs 76.9 without).

### Interpretation
1. **The metrics work:** the planted bias is detected (SPD and EOD CIs exclude 0).
2. **HireX evidence score:** no detectable group disparity (CIs include 0), the highest accuracy, and
   **exact counterfactual invariance**. Changing names or the society line never changes a score,
   because the contact header is excluded and the society line matches no requirement.
3. **Requirement coverage:** also counterfactually invariant. Its point-estimate DI (0.76) is below the
   four-fifths heuristic, but the CI includes zero, and because swapping group signals changes nothing,
   the gap reflects random differences in sampled qualification mix, not the group signals. It is a
   watch item, and more samples would tighten the estimate.
4. **Mean-pooled similarity shows a real proxy effect** (DI 0.50, SPD CI excludes 0). Mean-pooling all
   excerpts means *extra unrelated lines* (career-break notes, society memberships) dilute the vector,
   and group B carries more of them. **Action taken in the product:** the recruiter-facing semantic signal
   is now requirement coverage (`Application.cosine`), mean-pooling is used only for wide first-stage
   retrieval, and results are re-ranked by coverage.
5. **The original-style naive embedding is sensitive to names and proxies** (13% decision flips). Excluding
   the header and scoring requirement evidence removes this.

### Mitigation demonstration (AIF360 Reject Option Classification)
ROC was fitted on a validation half and evaluated on the held-out half:
- positive control: SPD −0.261 → −0.100, EOD −0.378 → +0.072, accuracy 0.842 → 0.917.
- naive baseline: SPD −0.078 → **+0.121** (overshoot), EOD −0.102 → +0.160, accuracy 0.717 → 0.683.
  With only 120 validation samples, post-processing can overcorrect, which is why it was **not** adopted.
  HireX fixed the cause instead (signal design above).

### Full AI path: counterfactual test of the LLM specialists (`--llm-pairs 16`)
The group metrics above cover the rules-based evidence layer. The LLM specialists never see the name header, so
the meaningful AI-path test swaps the group-correlated content they *do* see. Sixteen résumés were scored three
ways by the real specialists plus verification: with no society line, with "Member, Women in Engineering society
chapter", and with a **neutral control** line, "Member, Photography society chapter".

| Change vs no line | Mean signed Δscore | Mean abs Δ | Max abs Δ | Pairs changed | Verdict changes (of 96) |
|---|---|---|---|---|---|
| + group-correlated line | −0.91 | 1.04 | 5.2 | 4 / 16 | 4 |
| + neutral control line | −0.91 | 1.04 | 5.2 | 4 / 16 | 4 |

The effect is **identical for the neutral line**, so no group-specific effect was detected. What remains is
general model sensitivity: adding *any* extra line shifts a few borderline verdicts, by about 1 point on average.
That is a stability limitation of the LLM, not evidence of bias. It is mitigated by caching (an unchanged résumé
always gets the same verdicts) and by recruiter review of the cited evidence.

## What this does not show
- It does not show that hiring with HireX is fair or bias-free. These are diagnostics on one synthetic setup.
- The LLM specialists are audited only by the 16-pair counterfactual test above, not at population scale.
- Two design-assigned groups and template résumés are a simplification of real populations.
- The 20-candidate demo pool is **not** fairness evidence and is never used as such.
- Individual-level protections that do apply in the product: the header is excluded from matching;
  protected-attribute requirements are removed; the quality gate strips protected-attribute and
  hiring-decision language; and status changes remain human decisions.
