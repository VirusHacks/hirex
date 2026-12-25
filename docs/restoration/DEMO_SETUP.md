# Demo environment

All companies, people, emails (`.test`) and phone numbers are **fictional**. Scores are never stored in the
dataset: they are produced by the pipeline when you seed.

## First-time setup
```bash
cp backend/.env.example backend/.env           # add GEMINI_API_KEY(S) and a HIREX_SERVICE_TOKEN
cp frontend/.env.example frontend/.env.local   # same HIREX_SERVICE_TOKEN, a NEXTAUTH_SECRET
docker compose up -d mongo qdrant
uv venv -p 3.12 backend/.venv && uv pip install -p backend/.venv/bin/python -r backend/requirements.txt
(cd frontend && npm ci --legacy-peer-deps)
```

## Seed (local MongoDB only: the script refuses remote URIs)
```bash
cd backend && .venv/bin/python -m demo.seed --reset      # ~2 min of job analysis + ~3–10 min for 31 analyses
```
This creates 3 companies, 8 jobs, 20 candidates (PDF résumés in `backend/demo/resumes/`, three layouts), and 31
applications, then runs the real analysis on each. `--no-analyze` skips the LLM step; afterwards run
`python -m demo.analyze_pending`.

## Start
```bash
./dev.sh          # Mongo + Qdrant (Docker), AI service :8000, web :3000
```
- Web: http://localhost:3000 · AI health: http://localhost:8000/health

## Accounts (password for all: `HireX-demo-2026`, local demo only)
| Role | Email | Notes |
|---|---|---|
| Recruiter, Tarang Payments | `recruiter@tarang.test` | Payments backend, DevOps, Risk analyst |
| Recruiter, Vaidya Health | `recruiter@vaidya.test` | Clinical ML, Full-stack |
| Recruiter, Bazaarloop | `recruiter@bazaarloop.test` | Frontend, Inventory backend, Retail analyst |
| Candidate | `asha.verma@candidates.test` | strong payments backend (Scenario A) |
| Candidate | `rohan.mehta@candidates.test` | keyword stuffer (Scenario B) |
| Candidate | `ananya.das@candidates.test` | has a v2 résumé for Scenario F |
| Candidate (fresh) | `nikhil.sharma@candidates.test` | has no applications: use for the live apply demo (`backend/demo/resumes/nikhil.pdf`) |
Every candidate in `backend/demo/dataset.py` can sign in with the same password.

## Scenario materials
- F (changed evidence): sign in as Ananya → My applications → **Update résumé** on her Frontend application →
  choose `backend/demo/resumes/ananya_v2.pdf`. The analysis re-runs; open it as the Bazaarloop recruiter to see the
  change. To reset it afterwards, re-seed, or run `python -m demo.scenario_checks --with-f`, which shows before → after
  and restores v1.
- Injection: Rahul Bansal's application on the Payments role.

## Reset
```bash
cd backend && .venv/bin/python -m demo.seed --purge-e2e   # remove only Playwright-created users
cd backend && .venv/bin/python -m demo.seed --reset       # full reset and re-analysis
```

## LLM providers
`backend/.env` holds Gemini (8 keys), Groq and OpenRouter keys (OpenRouter restricted to `:free` models). They are tried
in `LLM_PROVIDERS` order. `curl localhost:8000/health` shows which providers are active. To add xAI Grok, set `XAI_API_KEY`.
After quota problems, re-run any degraded analyses with `cd backend && .venv/bin/python -m demo.analyze_pending --degraded`.

## Without an LLM key
Seeding and analysis still work. Every LLM node runs its deterministic fallback, the results say so, reliability is
medium or low, and the assistant shows a clear "needs an LLM provider" message. Retrieval, evidence verification,
scoring and fairness need no key.
