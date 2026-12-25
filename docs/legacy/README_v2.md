# HireX: evidence-based recruitment intelligence

HireX helps recruiters understand **why** a candidate fits a role. It does not stop at a match score. It parses
résumés into traceable excerpts, extracts each job's requirements, and runs a LangGraph agent pipeline. Specialists
judge each requirement against cited evidence, a verifier removes anything it can't trace to the résumé, and a
transparent formula turns verified evidence into scores. Recruiters see requirement-by-requirement quotes, unverified
items to clarify in interviews, an agent trace, and a grounded assistant. Candidates get semantic job recommendations
that explain each match.

> Originally a hackathon project. Restored and rebuilt in December 2026; see
> [`docs/restoration/`](docs/restoration/) for the audit, architecture, test report and what is original vs new.

## What's inside
| Path | What |
|---|---|
| `frontend/` | Next.js 15 app (candidate and recruiter UI, NextAuth, MongoDB via Mongoose) |
| `backend/hirex/` | FastAPI AI service: résumé ingestion, embeddings (all-MiniLM-L6-v2), Qdrant retrieval, LangGraph analysis, assistant |
| `backend/fairness/` | IBM AIF360 fairness audit on a synthetic population |
| `backend/demo/` | fictional dataset, PDF résumé renderer, seed and scenario checks |
| `backend/legacy/` | the original Flask cosine service (kept for reference) |
| `docker-compose.yml` | MongoDB + Qdrant (and optional full stack) |

## Quick start
```bash
cp backend/.env.example backend/.env            # set HIREX_SERVICE_TOKEN (+ GEMINI_API_KEY for LLM features)
cp frontend/.env.example frontend/.env.local    # same HIREX_SERVICE_TOKEN, a NEXTAUTH_SECRET
docker compose up -d mongo qdrant kafka
uv venv -p 3.12 backend/.venv && uv pip install -p backend/.venv/bin/python -r backend/requirements.txt
(cd frontend && npm ci --legacy-peer-deps)
(cd backend && .venv/bin/python -m demo.seed --reset)   # fictional companies, jobs, candidates and real analyses
./dev.sh                                                # AI service :8000 + web :3000
(cd backend && for n in 1 2 3; do .venv/bin/python -m hirex.worker --name w$n & done)   # Kafka analysis workers
```
Open http://localhost:3000 and sign in as `recruiter@tarang.test` / `HireX-demo-2026` (local demo data only).
Accounts and scenarios: [`docs/restoration/DEMO_SETUP.md`](docs/restoration/DEMO_SETUP.md).

Full Docker alternative: `docker compose --profile full up --build`. The embedding model is baked into the AI image.

## Scale: analyses run on Kafka
Every analysis is an event on `hirex.analysis.requests` (6 partitions). Workers (`python -m hirex.worker`) in one
consumer group pull those events and run the LangGraph pipeline; add workers to go faster. Delivery is at-least-once
(idempotent producer, commit after save); duplicates are skipped. Without `KAFKA_BOOTSTRAP` the API falls back to
in-process jobs. Measured (`python -m eval.run_queue_benchmark`, 12 real analyses, model cache off): **1 worker 150.5 s,
3 workers 38.2 s**.

## New in 2.3
- **Check my résumé** (candidates): the same evidence check recruiters see, on your own résumé, per requirement with
  the cited line and an honest tip.
- **Job-ad echo flag** (recruiters): résumé lines that repeat phrases distinctive to the job ad are marked and turned
  into interview questions; the score is not changed. Calibrated on 799 real résumés: only 2.1% echo their ad in two
  or more places (`python -m eval.run_jd_echo`). An AI-tailored résumé in our test did it four times.

## What works without paid credentials
Résumé parsing, embeddings, both retrieval directions, evidence verification, scoring, dashboards and the fairness
audit all run locally. Without an LLM key, the LLM steps use deterministic fallbacks (marked `degraded`, with lower
reliability) and the assistant is unavailable. With any of `GEMINI_API_KEY(S)`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`
(free models) or `XAI_API_KEY` you get requirement extraction, specialist judgements, summaries, interview questions
and the assistant. Providers are tried in `LLM_PROVIDERS` order, behind a cache and validation harness that makes
results reproducible (see `docs/restoration/MODEL_AND_EMBEDDING_NOTES.md`).

## How accurate is it?
- **Plain AI vs HireX** (`python -m eval.run_comparison`, same model `gemini-3.5-flash-lite`, cache off, 40 résumés):
  on hidden-text attacks, Plain AI is gamed (**92%** false credit / **+43.5** pts on keyword stuffing; **77%** / **+21.0** on stealth claims) while HireX holds **0%** and **3%** false credit; on attack wording never seen during development (`eval.run_heldout_attacks`) HireX holds **5%** on injections and **13%** on self-assertions vs Plain AI's **54%** / **97%**, but still credits **46%** of vague claims (Plain AI **92%**). Plain AI's own scores rank candidates poorly on long résumés and 8-candidate piles (**0.271** / **0.121** vs HireX **0.657**); `eval.run_ranking_check` shows that gain comes from HireX's deterministic scoring formula, not better judgement (**0** unusable replies vs Plain AI's **2**).
- **Controlled benchmark v2** (`python -m eval.run_benchmark`, 200 judgements): rules-only → HireX improves 4-class accuracy **0.590 → 0.735**, real evidence recall **72.5% → 91.2%**, paraphrased evidence accuracy **5% → 62.5%**, and **0%** false `demonstrated` or keyword stuffing; Plain AI gets higher clean accuracy (**0.785**) on short unattacked résumés.
- **Real résumés** (`python -m eval.run_netsol`, 60-pair sample, GPT-4o labels, not human): HireX strict agreement is **76.9%** (κ **0.404**, precision **0.769**, **0** unusable) vs Plain AI **81.4%** (precision **0.700**, **4/60** unusable).
- Full tables, rejected checks and limits: [`docs/restoration/ACCURACY_EVALUATION.md`](docs/restoration/ACCURACY_EVALUATION.md).

## Tests
```bash
cd backend && .venv/bin/python -m pytest -q tests      # 45 tests (unit + live Mongo/Qdrant integration)
cd frontend && npx playwright test                     # browser E2E tests against the running stack
cd backend && .venv/bin/python -m eval.run_benchmark   # controlled evidence-accuracy benchmark
cd backend && .venv/bin/python -m fairness.run_audit   # needs requirements-fairness.txt
```

## Honest scope
- Scores measure **verified evidence coverage of the job's requirements**, not a probability of job success.
- The fairness audit is a diagnostic on synthetic data, not a guarantee of bias-free hiring.
- Hiring decisions (status changes) are always made by people. HireX never rejects or contacts candidates.
- Known limits: no OCR for scanned PDFs; in-process background analysis (re-queued on restart); MiniLM recall is modest.
  See [`docs/restoration/FINAL_HEALTH_REPORT.md`](docs/restoration/FINAL_HEALTH_REPORT.md).

## License
MIT
