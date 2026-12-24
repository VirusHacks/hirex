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
docker compose up -d mongo qdrant
uv venv -p 3.12 backend/.venv && uv pip install -p backend/.venv/bin/python -r backend/requirements.txt
(cd frontend && npm ci --legacy-peer-deps)
(cd backend && .venv/bin/python -m demo.seed --reset)   # fictional companies, jobs, candidates and real analyses
./dev.sh                                                # AI service :8000 + web :3000
```
Open http://localhost:3000 and sign in as `recruiter@tarang.test` / `HireX-demo-2026` (local demo data only).
Accounts and scenarios: [`docs/restoration/DEMO_SETUP.md`](docs/restoration/DEMO_SETUP.md).

Full Docker alternative: `docker compose --profile full up --build`. The embedding model is baked into the AI image.

## What works without paid credentials
Résumé parsing, embeddings, both retrieval directions, evidence verification, scoring, dashboards and the fairness
audit all run locally. Without an LLM key, the LLM nodes use deterministic fallbacks (labelled as such, with lower
reliability) and the assistant is unavailable. With `GEMINI_API_KEY(S)` you get requirement extraction, specialist
judgements, summaries, interview questions and the assistant.

## Tests
```bash
cd backend && .venv/bin/python -m pytest -q tests      # 34 tests (unit + live Mongo/Qdrant integration)
cd frontend && npx playwright test                     # 11 browser E2E tests against the running stack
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
