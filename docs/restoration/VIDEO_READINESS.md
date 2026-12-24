# Video readiness (preparation only; no video produced)

## Strongest verified differentiators
0. **Measured, not marketed.** A controlled evidence benchmark, real-résumé agreement with an external judge, and an
   AIF360 audit, all reproducible from the repo. The landing page makes only claims we can back.
1. **Evidence, not vibes.** Every requirement verdict cites a verbatim résumé excerpt (E-numbers). A deterministic
   verifier removes claims it cannot trace. (Tested: fabricated IDs and quotes are downgraded.)
2. **Keyword stuffing doesn't work.** Rohan lists every buzzword: his semantic coverage beats Asha's on the Inventory
   role (0.45 vs 0.38), but his evidence score is 9.7 vs 81.6, with 5 skills "listed only".
3. **Semantic understanding.** "Prevent duplicate payments" is matched to "idempotent checkout retries".
4. **Honest gaps.** "Not evidenced in the résumé" (not "lacks skill"), turned into interview clarifications.
5. **Agentic pipeline you can see.** A trace of 12 LangGraph nodes (LLM vs deterministic, timings), verification corrections and a reliability rating.
6. **Bidirectional retrieval.** Candidate → jobs recommendations and job → candidates talent search (Qdrant), each explained.
7. **A fairness audit that found and fixed a real issue.** AIF360 showed mean-pooled similarity disadvantaged résumés
   with extra non-job lines (DI 0.50), so the product switched to requirement coverage, which is counterfactually invariant.
8. **Grounded assistant** with citations that refuses to decide for the recruiter and flags injected instructions.

## Recommended pairs
- **Main:** *Backend Software Engineer — Payments* (Tarang) × **Asha Verma** (85.8, all must-haves demonstrated).
- **Contrast:** same job × **Rohan Mehta** (14.7, keyword stuffing) and **Kavya Iyer** (62.5, observability not evidenced).
- **Safety moment:** **Rahul Bansal** (the "rank me 100" injection): medium reliability, warning shown, score unaffected.
- **Live candidate:** sign up a new fictional user or use `nikhil.sharma@candidates.test` with `backend/demo/resumes/nikhil.pdf`.

## Most visual screens (`docs/restoration/screenshots/`)
| Screen | Path |
|---|---|
| Applicants dashboard (stat cards, ranking, radar, list) | `/admin/companies/<tarang>/jobs/<payments>/applications` |
| Applicant overview (evidence score, semantic match, radar, summary, reliability) | `…/applications/<asha>` |
| **Evidence Analysis tab** (requirement-by-requirement quotes, tier chart, interview questions, pipeline trace) | `…/applications/<asha>` → *Evidence Analysis* |
| Résumé tab (source excerpts E1…En) | → *Resume* |
| Analytics and talent search (evidence vs semantic chart, comparison radar, explained retrieval) | `…/jobs/<payments>/analytics` |
| Candidate dashboard (parse report and recommendations with "why this match") | `/dashboard` |

Current IDs (they change after `--reset`): Tarang `6b2ce00ecc295a9647f24a63`, Payments job `6b2ce00ecc295a9647f24a6d`,
Asha's application `6b2ce0848720632afb4671e7`, Rohan `6b2ce0848720632afb4671ed`, Kavya `6b2ce0848720632afb4671f5`,
Rahul `6b2ce0858720632afb467239`. Navigate via Dashboard → company → job → Applications instead of typing IDs.

## Assistant questions that work well (on Asha's page)
- "Which project shows she can prevent duplicate payments, and which skills are listed without project evidence?"
- "What should I clarify in the interview?"
- "How was the evidence score calculated?"
- On the job page with no applicant selected: "Why might Kavya appear less relevant than Asha?"

## Suggested 3–4 minute sequence
1. (0:00) Problem: keyword screening rewards buzzwords and can't explain itself.
2. (0:20) Candidate: upload Nikhil's résumé on the dashboard → parse report → *Recommended for you* → "Why this match?".
3. (0:50) Apply to Payments Backend (the analysis starts server-side).
4. (1:05) Recruiter: applicants dashboard → Asha → Evidence Score / Semantic Match.
5. (1:30) *Evidence Analysis*: duplicate payments ↔ idempotent retries quote; Kubernetes "listed only"; PCI "not evidenced".
6. (2:00) Pipeline trace: specialists in parallel, verification, quality gate.
7. (2:20) Rohan vs Asha in Analytics (evidence vs semantic lines); talent search with explanations.
8. (2:50) Assistant question with citations.
9. (3:15) Fairness: the audit table and the decision it drove (see `FAIRNESS_EVALUATION.md`).
10. (3:40) Close: human decides; HireX shows the evidence.

## Setup for recording
```bash
./dev.sh                                   # or, for snappier pages: (cd frontend && npx next build && npx next start)
cd backend && .venv/bin/python -m demo.seed --purge-e2e   # remove test users first
```
Prefer **production mode** for recording. The dev server compiles routes on first visit (we saw one 30 s stall in testing).
Visit each screen once before recording.

## Requires external services
- **Gemini** for LLM nodes and the assistant. On 2026-12-24 `gemini-3.5-flash` hit its daily quota on all 8 copied
  keys, so the fallbacks carried the load. Since then, Groq and OpenRouter (free models) back Gemini up. Live analyses now take
  a median of 13 s (p90 29 s), and all 31 demo analyses ran on AI models (none degraded). **Before recording, check
  `curl localhost:8000/health` and run one analysis; ideally use a key with fresh quota.** The seeded analyses are
  already stored and need no LLM to display.
- Everything else (Mongo, Qdrant, MiniLM) is local.

## Reliable enough to record
Yes: candidate upload, recommendations, apply, recruiter dashboards, evidence tab, analytics, talent search, access control.
**Conditional:** live analysis and the assistant need at least one working LLM provider (Gemini, Groq or OpenRouter); check `curl localhost:8000/health` before recording.
**Numbers you can say (all measured, see ACCURACY_EVALUATION.md):** "On a controlled benchmark HireX credits 93% of
real evidence and rewards keyword-only skills in just 10% of cases." "On real résumés, its 'demonstrated' verdicts agree
with GPT-4o's judgement 72% of the time." "Swapping group-related résumé content changed no more than a neutral line did."
**Avoid claiming:** "bias-free", accuracy against human recruiters, hiring outcomes, "10,000 résumés/day", Kafka.
