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
- F (changed evidence): sign in as Ananya → My applications → her Frontend application. Replacing the résumé uses
  `POST /api/applications/:id/resume`, which has no UI button yet; in a demo, run
  `python -m demo.scenario_checks --with-f` (it shows before → after, then restores v1), or upload
  `ananya_v2.pdf` through the API.
- Injection: Rahul Bansal's application on the Payments role.

## Reset
```bash
cd backend && .venv/bin/python -m demo.seed --purge-e2e   # remove only Playwright-created users
cd backend && .venv/bin/python -m demo.seed --reset       # full reset and re-analysis
```

## Without an LLM key
Seeding and analysis still work. Every LLM node runs its deterministic fallback, the results say so, reliability is
medium or low, and the assistant shows a clear "needs an LLM provider" message. Retrieval, evidence verification,
scoring and fairness need no key.
