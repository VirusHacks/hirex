# HireX — Repository Audit (2026-12-24)

Scope: local checkout `job-portal-iit-delhi` (primary source of truth), the sibling
`gen-ed` project (reusable LangGraph agents), and probes of the historical endpoints.

## 1. Repository archaeology

| Finding | Evidence |
|---|---|
| Git history holds **one real commit** (`4123200`, 234 files, the initial import). The 20 later commits touch only `dummy.txt`; their messages ("Kafka worker", "AIF360 integration", "skill agent"…) do not correspond to code. | `git show --stat` for every commit |
| No earlier implementation of any missing feature exists in history. Nothing to recover from git. | same |
| 227 files show as modified, but `git diff --ignore-cr-at-eol` leaves only `frontend/README.md`. They are line-ending changes (CRLF), not work. | `git diff --stat` comparison |
| `frontend/.env` exists and holds **placeholders only** (its own header says so). No working credentials are in the repo. | value-shape check (values not printed) |
| **Secret leak:** `backend/hire_delhi.ipynb` cell 94 contains a literal ngrok auth token, committed to a public repository. **Revoke it.** | regex scan (value not printed) |
| No tests, CI, Docker Compose, seed data that matches the schemas, or n8n workflow exports exist. | file inventory |

## 2. External dependencies (probed 2026-12-24)

| Endpoint | Used by | Result |
|---|---|---|
| `hirexdelhi.app.n8n.cloud/webhook/cf1ebf23…` | `ApplicationModal.jsx:189` (AI analysis) | **404 — "No instance here"**; n8n Cloud instance deleted |
| `cosine-backend.vercel.app/match` | `ApplicationModal.jsx:199` (similarity) | **500** on POST (expired OpenAI key behind `backend/app.py`) |
| OpenAI `gpt-4o`, `gpt-4o-mini` | `/api/ai/agent`, `/api/parseResume` | no key configured |
| Gemini `gemini-pro` (retired) + SerpAPI | `/api/ai/jobs/[id]/{applicants,pathway}` | retired model, no key, code crashes |
| Cloudinary | résumé and logo uploads | no credentials; application submit returns 500 |
| Qdrant Cloud (notebook only) | `hire_delhi.ipynb` | never wired into the app |

## 3. ML / notebook audit

| Item | Status | Notes |
|---|---|---|
| `all-MiniLM-L6-v2` Sentence Transformer | **Experimental** (notebook) | encoded summarised JDs and résumés from Kaggle datasets |
| BART summariser (`bart-large-cnn` fine-tuned on SAMSum) | **Experimental** | summarised texts before embedding |
| Qdrant `jobs` / `resumes` collections, top-K both directions | **Experimental** | Qdrant Cloud; `match_jobs_to_resumes` / reverse; plus a Flask app over ngrok with `/match`, `/add_job`, `/add_resume` |
| OpenAI `text-embedding-3-small` cosine | **Deployed** (`backend/app.py`) | single pairwise similarity, not retrieval |
| "Bias removal" | **Deployed, but not AIF360** | `remove_bias()` lowercases text and replaces a few pronouns |
| IBM AIF360 | **Never implemented** | absent from notebook, requirements and code |
| 5-section agentic scoring | **Deployed via n8n (lost)** | only its contract survives: `Application.aiAnalysis` |
| `gen-ed/backend` LangGraph graph | **Reusable (sibling project)** | extract → 5 parallel section scorers → weighted aggregate; Pydantic schemas; Gemini REST client with key rotation, retries and model fallback |

## 4. Feature health table

Legend for backend status: ✅ works · ⚙️ works given config · 🟡 partial · 🔌 n8n-dependent · ⏳ expired endpoint · 🧪 hardcoded · ❌ missing · 🗑 obsolete

| Feature | Frontend status | Backend status | Dependency | Problem | Proposed fix | Priority |
|---|---|---|---|---|---|---|
| App start / DB | ok | ⚙️ | MongoDB | placeholder URI; `dbConnect` logs the URI and calls `process.exit` | local Mongo via Docker Compose; stop logging the secret | P0 |
| Sign up / sign in | works (fallback path) | ✅ | NextAuth | calls missing `/api/custom-signin`; inconsistent redirects; no Suspense | remove the dead call; one redirect rule | P0 |
| Résumé parsing | client pdf.js | ⏳ | OpenAI | prompt says "infer reasonable placeholders" (fabrication); no key | server-side parsing in the AI service; no inference of missing data | P0 |
| AI candidate analysis | modal | 🔌 | n8n | instance gone; **scores computed in the browser and trusted by the server** (forgeable) | server-side LangGraph pipeline writes `aiAnalysis` itself | P0 |
| Similarity score | modal | ⏳ | cosine-backend + OpenAI | 500; pairwise only | local MiniLM + Qdrant retrieval | P0 |
| Application submit | modal | 🟡 | Cloudinary | upload required, so 500; `resumeText` never persisted | local file storage owned by the AI service | P0 |
| Applicant list dashboard | real charts | 🟡 | `aiAnalysis` | all zeros without analysis; radar averages include unscored applicants | feed real analysis; exclude unscored from averages | P0 |
| Applicant detail | partly mock | 🧪 | – | mock résumé data, mock notes, fabricated "score progression" line chart | render parsed résumé, real evidence; remove the fake progression | P1 |
| Job analytics page | fully mock | 🧪 | – | `sampleApplications` constant; not linked | drive it from real applications | P1 |
| Recruiter AI assistant | fragile | ⏳ | OpenAI gpt-4o | JSON vs `useChat` stream mismatch; **no auth**; no grounding in résumé text | grounded assistant in the AI service; auth plus tenant check in Next | P1 |
| Bidirectional retrieval | none | ❌ | – | notebook only | Qdrant `jobs` + `applications` collections; recommendation and talent-search endpoints | P1 |
| Fairness (AIF360) | none | ❌ | – | never implemented; README claims it | separate reproducible AIF360 audit on synthetic data | P1 |
| AI ranking / pathway routes | none | 🗑 | gemini-pro, SerpAPI | crash; unused | leave unused; document as obsolete | P3 |
| My applications (candidate) | broken | 🟡 | – | calls a broken route; wrong field names | use `/api/users/applications`; fix fields | P0 |
| Job browse | partial | 🟡 | – | `[x]` bug; pagination key; JobCard field names; filters ignored | fix the field mapping | P2 |
| Profile edit | edits lost | 🟡 | Cloudinary | schema mismatch; `FileReader` on the server | minimal: résumé upload through the AI service | P2 |
| Company CRUD | works | 🟡 | Cloudinary | trusts client `userId`; mass assignment | take owner from the session; allow-list fields | P2 |
| Job create / edit | partial | 🟡 | – | UI enum values not in schema, so 500 | align schema enums with the UI | P2 |
| Tenant isolation | – | ❌ | – | `companies/[id]/applications`, `applications/[id]`, `jobs/[id]/applications` GET and `/api/ai/*` have no ownership checks; users API lets any employer edit any user | ownership guard helper on every recruiter route | P0/P2 |
| Legacy `application/*`, `test-signin`, `example`, `jobs/admin`, `save` | none | 🗑 | – | broken; `test-signin` is a password oracle | delete the dangerous ones | P2 |
| Seeder | button | 🗑 | faker | wipes the DB, then fails silently; `process.exit` | new reproducible seed script with fictional data | P0 (demo) |
| Docs / setup | – | – | – | README claims (Kafka, "30% accuracy", AIF360) are unsupported | rewrite with verified claims | P2 |
