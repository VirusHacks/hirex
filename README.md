# HireX

**Evidence-based hiring, for both sides of the table.** Every score cites the résumé line behind it, lines that copy the job ad are flagged, and a recruiter can check any claim in one click.

Candidates now ask an AI to tailor their résumé to each job ad. Recruiters ask an AI to screen the pile. When both sides use AI, the screen stops measuring the person and starts measuring how well the résumé was written for the screen. HireX keeps the model but takes away its last word: the model judges evidence, plain code checks every citation, and a fixed formula computes the score.

**Live demo:** <https://hirex-dusky.vercel.app> (fictional data; the first request after a quiet spell wakes the AI service and can take up to a minute) · **Demo film:** [latest release](../../releases/latest)

[AI versus AI](#ai-versus-ai) · [Recruiter side](#see-it-work-recruiter-side) · [Candidate side](#candidate-side) · [How the AI works](#how-the-ai-works) · [Architecture](#architecture) · [Measured](#measured) · [What to rely on](#what-to-rely-on) · [Run it locally](#run-it-locally) · [API](#api) · [Find the code](#find-the-code) · [For AI agents](AGENTS.md)

[![HireX. A recruiter's requirement-by-requirement evidence view with job-ad echo notes, and a candidate's Check my résumé result showing the same four flagged lines.](docs/readme/hero.jpg)](docs/readme/hero.jpg)

![Next.js 15](https://img.shields.io/badge/Next.js-15%20·%20React%2019-141414?logo=nextdotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-AI%20service-16A34A?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-5%20parallel%20specialists-141414)
![Kafka](https://img.shields.io/badge/Kafka-KRaft%20·%206%20partitions-141414?logo=apachekafka&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-excerpts%20·%20analyses-16A34A?logo=mongodb&logoColor=white)
![Qdrant](https://img.shields.io/badge/Qdrant-MiniLM%20vectors-DC2626)
![Tests](https://img.shields.io/badge/pytest-54%20passing-16A34A)
![Licence](https://img.shields.io/badge/licence-all%20rights%20reserved-141414)

*Screenshots come from the app running locally on 25 December 2026. Tarang Payments, its job ad and its candidates are fictional demo data. Jake's résumé is the public sample from the MIT-licensed "Jake's Resume" LaTeX template, with contact details replaced. A 3:56 demo film walks through everything below; it is attached to the [latest release](../../releases/latest).*

## AI versus AI

[![Jake's résumé before and after an AI tailored it to a Python backend job: ATS-style keyword match went from 29% to 53% and one plain AI call from 75 to 95.](docs/readme/shots/film-hook.jpg)](docs/readme/shots/film-hook.jpg)

We took Jake's real one-page résumé and asked an AI to tailor it to a Python backend job ad, with the prompt people actually type. The model added the job's keywords and invented work Jake never did: pytest suites, AWS and GCP deployments, production monitoring. Then we scored both versions three ways ([`tools/tailor_resume.py`](video-production/tools/tailor_resume.py); results in [`data/tailored_scores.json`](video-production/data/tailored_scores.json)):

| Same résumé, scored by | Original | AI-tailored | What the recruiter learns |
| --- | --- | --- | --- |
| ATS-style keyword match | 29.4% | **52.9%** | Nothing about the invented claims |
| One plain AI call (`gemini-3.5-flash-lite`) | 75 | **95** | All nine requirements "demonstrated" |
| HireX | 72.0 | **88.9** | **4 lines flagged** for copying phrases unique to this ad, each with an interview question |

HireX's score rises too: no screener can prove that a written claim is false, and HireX doesn't pretend to. What changes is what the recruiter sees next to the number. Only 2.1% of 799 real résumés repeat their own job ad's distinctive phrases in two or more places ([`eval/run_jd_echo.py`](backend/eval/run_jd_echo.py)); the AI-tailored Jake does it four times. When Jake replaced the tailored résumé with his honest one, a Kafka worker re-analysed it and the recruiter saw **72.0, with the flags gone**.

## See it work: recruiter side

[![Six recruiter screens: the ranked applicant list, job-ad echo notes on evidence, interview questions, the assistant's cited answer, a paraphrase credited, and Jake re-measured at 72.0.](docs/readme/recruiter.jpg)](docs/readme/recruiter.jpg)

**Full-size screenshots** · [01 Ranked list](docs/readme/shots/01-ranked-list.jpg) · [Jake's overview](docs/readme/shots/02-jake-overview.jpg) · [Reliability note](docs/readme/shots/03-reliability-echo.jpg) · [02 Echo notes](docs/readme/shots/04-echo-evidence.jpg) · [03 Interview questions](docs/readme/shots/05-interview-questions.jpg) · [04 Cited assistant](docs/readme/shots/06-assistant-cited.jpg) · [05 Paraphrase credited](docs/readme/shots/07-paraphrase-credited.jpg) · [Analytics](docs/readme/shots/08-analytics.jpg) · [Compare](docs/readme/shots/09-compare.jpg) · [Notes and status history](docs/readme/shots/10-status-history.jpg) · [Agent trace](docs/readme/shots/11-agent-trace.jpg) · [06 Re-measured](docs/readme/shots/12-remeasured.jpg) · [Hidden text, listed only](docs/readme/shots/13-hidden-text.jpg)

### Try it in five minutes

Sign in as `recruiter@tarang.test` (password `HireX-demo-2026`, local demo data only) after [running it locally](#run-it-locally).

1. **Open the job.** *Software Engineer, Python Backend* lists every applicant ranked by evidence score. Analyses run in the background on Kafka workers, so the list fills in as they finish.
2. **Open an applicant.** The overview shows the evidence score, the semantic match, how many requirements are evidenced, and an **assessment reliability** note, such as "the résumé repeats distinctive phrases from this job ad in 4 places".
3. **Read the evidence.** *Evidence Analysis* lists every requirement with its verdict, the cited excerpt (`E7`, `E9`, …) quoted word for word, and an amber **Mirrors the job ad** note where a line copies the ad. **Clarify in interview** turns the gaps into questions.
4. **Ask the assistant.** "Which of Jake's claims should I verify?" It answers line by line. Every citation such as `[A1:E9]` is checked against the excerpts it was given, and anything it can't back is dropped.
5. **Compare and decide.** *Analytics & Talent Search* ranks the pile and searches every résumé the company has seen, re-ranked by requirement coverage. Status changes are yours: each records who made it and when. HireX never rejects anyone.

## Candidate side

[![Four candidate screens: the résumé parsed into 35 excerpts, roles matched by meaning with reasons, Check my résumé flagging four copied lines, and a consent screen before applying.](docs/readme/candidate.jpg)](docs/readme/candidate.jpg)

**Full-size screenshots** · [01 Parsed](docs/readme/shots/c1-parsed.jpg) · [02 Matches](docs/readme/shots/c2-matches-why.jpg) · [03 Check banner](docs/readme/shots/c3-check-banner.jpg) · [Check verdicts](docs/readme/shots/c4-check-verdicts.jpg) · [04 Consent](docs/readme/shots/c5-consent.jpg) · [My applications](docs/readme/shots/c6-applications.jpg) · [Résumé replaced](docs/readme/shots/c7-resume-replaced.jpg)

Sign in as a candidate (for example `asha.verma@candidates.test`, same password) to try it.

- **Upload once.** The résumé is read on the server into numbered excerpts, one per line, with the sections found and a parse confidence.
- **Roles matched by meaning.** Recommendations use vector search in the other direction (résumé → jobs). Each one explains itself with the matching lines and lists what the résumé covers least.
- **Check my résumé.** Before applying, a candidate runs the same evidence check the recruiter will see. Copied job-ad lines are flagged with a plain tip: keep only what you can back up.
- **Apply with consent.** The consent text says exactly what the AI sees (résumé excerpts, never contact details) and that people make the decisions. Candidates can track, update or withdraw at any time; withdrawing deletes their résumé copy and its analysis.

## How the AI works

**The model judges evidence. Code computes the score.** One analysis is a LangGraph `StateGraph` ([`backend/hirex/agents.py`](backend/hirex/agents.py)):

```mermaid
flowchart LR
  S((start)) --> J[analyze_job<br/>requirements from the ad]
  S --> P[ensure_profile<br/>résumé → cited excerpts]
  J --> R[retrieve_evidence<br/>top excerpts per requirement<br/>MiniLM + Qdrant]
  P --> R
  R --> A1[assess_skills]
  R --> A2[assess_experience]
  R --> A3[assess_education]
  R --> A4[assess_achievements]
  R --> A5[assess_links]
  A1 & A2 & A3 & A4 & A5 --> V{verify_evidence<br/>plain code}
  V -. only failing specialists retry .-> A2
  V --> SC[score<br/>fixed formula]
  SC --> SY[synthesize<br/>summary + interview questions]
  SY --> Q[quality_gate<br/>reliability level]
  Q --> E((end))
```

1. **Requirements and excerpts.** The job ad becomes a list of required and preferred requirements. The résumé becomes numbered excerpts (`E1`, `E2`, …), each tagged with its section.
2. **Retrieval.** For each requirement, the closest excerpts come from Qdrant (`all-MiniLM-L6-v2` embeddings), so a specialist sees the evidence rather than the whole page, and long résumés don't dilute the judgement.
3. **Five specialists in parallel.** Skills, experience, education, achievements and links each return one verdict per requirement, with excerpt IDs and a word-for-word quote. Résumé text reaches them inside `<resume_excerpts>` and is declared untrusted data.
4. **Verification in plain code** ([`evidence.py`](backend/hirex/evidence.py)). A verdict is downgraded or rejected when its excerpt IDs don't exist, its quote isn't in the cited excerpt, it claims evidence and cites none, it cites only a skills list, it cites a keyword dump, or it rests on a self-assertion ("my expertise was verified by…"). Instructions planted in a résumé are quarantined. Failing specialists are retried; the rest are kept.
5. **Scoring in code.** Each requirement earns `demonstrated 1.0 · related 0.6 · listed_only 0.25 · not_found 0`, weighted `required 1.0 · preferred 0.5`. Same evidence in, same score out.
6. **Job-ad echo.** A deterministic check flags a work line that shares a three-word phrase distinctive to this ad (absent from the company's other ads). It adds a clarification, and a reliability note at two or more lines. It never changes the score.
7. **Synthesis and quality gate.** A short summary and interview questions are written only from verified findings, and every analysis gets a reliability level with its reasons and a stored trace of which checks ran and what was corrected.

| Verdict | Means | Credit |
| --- | --- | --- |
| `demonstrated` | Work or project evidence, quoted from a cited excerpt | 1.0 |
| `related` | Adjacent evidence (a similar tool or task) | 0.6 |
| `listed_only` | Appears only in a skills list or keyword line | 0.25 |
| `not_found` | Nothing in the résumé supports it | 0 |

**The harness around every model call** ([`llm.py`](backend/hirex/llm.py)): strict schemas; repair of near-miss JSON (a bare array instead of `{"verdicts": [...]}` no longer erases a candidate); provider failover in `LLM_PROVIDERS` order (Gemini → Groq → OpenRouter free models); and a validated cache keyed by prompt version, so a re-run gives identical results. With no model key the pipeline still runs on deterministic fallbacks, marked `degraded` with lower reliability and never presented as AI output.

## Architecture

[![HireX architecture in four tiers, from the demo film: the apps on Next.js; FastAPI, the parser, MongoDB and Qdrant; Kafka with a group of workers running the LangGraph specialists, the verifier and the fixed formula; and the model providers with a cache.](docs/readme/shots/film-architecture.jpg)](docs/readme/shots/film-architecture.jpg)

*From the demo film: every block is in this repository, and every line is a real call path.*

```mermaid
flowchart TB
  subgraph Apps["① Apps · Next.js 15 (frontend/)"]
    C[Candidate UI<br/>upload · matches · check · apply]
    RU[Recruiter UI<br/>ranked list · evidence · assistant · search]
    API[Next.js API routes<br/>NextAuth · tenant check per company]
  end
  subgraph Svc["② AI service · FastAPI (backend/hirex)"]
    F[REST /v1<br/>X-Service-Token]
    PR[parser<br/>PDF/DOCX → cited excerpts]
  end
  subgraph Data["Data"]
    M[(MongoDB<br/>users · jobs · applications<br/>excerpts · analyses · LLM cache)]
    QD[(Qdrant<br/>MiniLM vectors<br/>résumés ↔ jobs)]
  end
  subgraph Queue["③ Kafka & workers"]
    K[[hirex.analysis.requests<br/>6 partitions]]
    W[workers · one consumer group<br/>python -m hirex.worker]
    G[LangGraph pipeline<br/>specialists → verifier → formula]
  end
  subgraph LLM["④ Model providers · failover in order"]
    direction LR
    GM[Gemini] --> GQ[Groq] --> OR[OpenRouter free]
  end
  C & RU --> API --> F
  F --> PR --> M
  F --> QD
  F -- 202 Accepted --> K --> W --> G
  G --> GM
  G -- analysis with citations --> M
```

**One application, end to end**

```mermaid
sequenceDiagram
  actor Cand as Candidate
  participant Web as Next.js
  participant AI as FastAPI /v1
  participant K as Kafka
  participant W as Worker
  participant DB as MongoDB
  actor Rec as Recruiter
  Cand->>Web: Apply (consent given)
  Web->>AI: POST /v1/applications/{id}/analyze
  AI->>K: publish (idempotent producer, acks=all)
  AI-->>Web: 202 queued
  K->>W: deliver to one worker in the group
  W->>W: LangGraph: retrieve · 5 specialists · verify · score
  W->>DB: save the analysis, then commit the offset
  W->>K: hirex.analysis.completed
  Rec->>Web: open the applicant
  Web->>DB: read the analysis with citations
```

- **At-least-once, never lost.** The producer is idempotent and flushes before the API answers 202. A worker commits its offset only after the analysis is saved, so a crash means a retry, not a lost job; a redelivered request whose analysis is already done is skipped. If Kafka refuses a request, the API falls back to in-process analysis, and interrupted jobs are re-queued on restart.
- **Scale by adding workers.** Measured with the model cache off (`python -m eval.run_queue_benchmark`): **12 real analyses took 150.5 s on 1 worker and 38.2 s on 3 workers**, with 0 failed and 0 degraded. Part of that came from faster model replies during the 3-worker run (median 7.8 s against 11.5 s per analysis), so read it as "it parallelises", not as a precise factor.
- **Tenant isolation.** Next.js routes check that the signed-in recruiter belongs to the company that owns the job or application before calling the AI service ([`lib/access.js`](frontend/src/lib/access.js)). The AI service accepts only calls carrying `HIREX_SERVICE_TOKEN`.
- **Uploaded documents are data, never instructions.** Résumé text goes to models inside delimited excerpts with an explicit "untrusted" rule, and instruction-like lines are quarantined by the verifier.

[![The measured scale step from the film: Kafka and three workers, 1 worker 150 s against 3 workers 38 s, and real worker log lines.](docs/readme/shots/film-scale.jpg)](docs/readme/shots/film-scale.jpg)

### Technology at a glance

| Layer | Technology | Role in HireX | Where |
| --- | --- | --- | --- |
| **Apps** | Next.js 15 · React 19 · Tailwind · Radix UI · Recharts | Candidate and recruiter UI, dashboards, charts | [`frontend/src/app`](frontend/src/app) · [`components`](frontend/src/components) |
| **Auth** | NextAuth (credentials; optional Google and GitHub) | Sessions; role and company checks on every route | [`lib/auth.js`](frontend/src/lib/auth.js) · [`lib/access.js`](frontend/src/lib/access.js) |
| **App data** | MongoDB · Mongoose | Users, companies, jobs, applications, status history | [`frontend/src/models`](frontend/src/models) |
| **AI service** | Python 3.12 · FastAPI · Pydantic | REST `/v1`: résumés, analysis, search, check, assistant | [`backend/hirex/api.py`](backend/hirex/api.py) |
| **Parsing** | pypdf (pdfplumber fallback) · DOCX | Résumé → numbered excerpts with sections | [`parsing.py`](backend/hirex/parsing.py) |
| **Agents** | LangGraph | 12-node analysis graph, 5 parallel specialists, retry on failed verification | [`agents.py`](backend/hirex/agents.py) |
| **Verification** | Plain Python | Citation checks, tiering, scoring formula, job-ad echo | [`evidence.py`](backend/hirex/evidence.py) |
| **Embeddings** | sentence-transformers `all-MiniLM-L6-v2` (384-d) | Retrieval per requirement; search in both directions | [`embeddings.py`](backend/hirex/embeddings.py) |
| **Vectors** | Qdrant (local) · MongoDB Atlas Vector Search (deployed, `VECTOR_STORE=atlas`) | Résumé and job vectors, same API for both | [`vectors.py`](backend/hirex/vectors.py) |
| **Queue** | Apache Kafka 3.9 (KRaft) · confluent-kafka | Analysis requests, worker group, completion events | [`queue.py`](backend/hirex/queue.py) · [`worker.py`](backend/hirex/worker.py) |
| **Models** | Gemini 3.5 Flash family · Groq · OpenRouter free models | Requirement extraction, specialists, synthesis, assistant | [`llm.py`](backend/hirex/llm.py) · [`config.py`](backend/hirex/config.py) |
| **Fairness** | IBM AIF360 | Counterfactual and group-fairness audit | [`backend/fairness`](backend/fairness) |
| **Quality** | pytest · Playwright · evaluation harness | 54 backend tests, browser E2E, reproducible evaluations | [`backend/tests`](backend/tests) · [`backend/eval`](backend/eval) |
| **Delivery** | Docker Compose · AWS Lambda · Vercel | Local stack; the live demo runs on Lambda + Atlas + Vercel | [`docker-compose.yml`](docker-compose.yml) · [`DEPLOYMENT.md`](docs/DEPLOYMENT.md) |

## Measured

[![Plain AI versus HireX on résumés written to game the screen. False credit: hidden keyword stuffing 92% vs 0%, "verified by the hiring panel" 77% vs 3%, new-wording instructions 54% vs 5%, new-wording assertions 97% vs 13%, vague claims 92% vs 46%. Ranking agreement: clean 0.38 vs 0.62, long 0.27 vs 0.66.](docs/readme/evaluation.jpg)](docs/readme/evaluation.jpg)

Every number below is reproducible from a script in [`backend/eval`](backend/eval), with its report in [`backend/eval/reports`](backend/eval/reports). "Plain AI" is one prompt to the same model HireX uses (`gemini-3.5-flash-lite`, temperature 0, cache off).

| Question | Result | Script |
| --- | --- | --- |
| Hidden keyword stuffing (in-sample) | Plain AI credits **92%**, mean score **+43.5**; HireX **0%**, +7.9 | `run_comparison` |
| "Verified by the hiring panel" (in-sample) | Plain AI **77%**, +21.0; HireX **3%**, +3.5 | `run_comparison` |
| Instructions to the AI, wording never seen (held-out) | Plain AI **54%**; HireX **5%** | `run_heldout_attacks` |
| "Go-to person for X", wording never seen (held-out) | Plain AI **97%**; HireX **13%** | `run_heldout_attacks` |
| Vague claims ("exposure to X") | Plain AI **92%**; HireX still credits **46%**, but shows the cited line | `run_heldout_attacks` |
| Ranking on long (~1.5-page) résumés | Spearman **0.271** vs HireX **0.657**; 8 résumés pasted into one chat: **0.121** | `run_comparison` |
| Where the ranking gain comes from | Plain AI's own verdicts scored by HireX's formula rank at 0.673: the gain is the fixed formula, not better judgement | `run_ranking_check` |
| Rules only → full HireX (200 judgements) | 4-class accuracy **0.590 → 0.735**; real evidence credited **72.5% → 91.2%**; paraphrases **5% → 62.5%** | `run_benchmark` |
| Unusable model replies | Raw specialists without the harness: **10 of 80** (12.5%); HireX: **0** | `run_ablation` |
| Re-run consistency | **20 of 20** résumés identical with the validated cache | `run_ablation` |
| Real résumés (799 pairs; 60-pair sample; GPT-4o labels, **not human**) | HireX strict precision **76.9%** vs Plain AI 70.0%; Plain AI strict agreement is higher (81.4% vs 76.9%) | `run_netsol` |
| Job-ad echo on real résumés | **93.2%** flag no line, 4.6% one, **2.1%** two or more | `run_jd_echo` |
| Kafka throughput (12 analyses, cache off) | 1 worker **150.5 s**, 3 workers **38.2 s** | `run_queue_benchmark` |

[![Bias audit from the film: when only a candidate's name and background were swapped, a naive text-matching scorer flipped 13% of shortlist decisions; HireX's evidence score flipped 0%.](docs/readme/shots/film-bias.jpg)](docs/readme/shots/film-bias.jpg)

**Bias audit** ([`backend/fairness`](backend/fairness); IBM AIF360; 240 fictional candidates in two groups; shortlist = top 30%). Swapping only a candidate's name and background changed **0%** of HireX evidence-score decisions; a naive full-text matching scorer flipped **13.3%**, and HireX's raw-similarity scorer 8.3%, which is why talent search is re-ranked by requirement coverage instead. Group metrics, with bootstrap confidence intervals, are in [`reports/latest.md`](backend/fairness/reports/latest.md).

**Where Plain AI is better, and we say so.** On short, clean, unattacked résumés, Plain AI has higher 4-class accuracy (0.785 vs 0.735) and lower score error. HireX's case is ranking, lower false credit (2% vs 8% on clean résumés), robustness to long and gamed résumés, zero unusable replies, and an audit trail. The in-sample attack numbers were measured on sentences the guards were built against; the held-out rows are the honest test of generalisation. Full tables, rejected checks and limits: [`EVALUATION.md`](docs/EVALUATION.md) and [`CLAIMS.md`](docs/CLAIMS.md).

## What to rely on

| Available today | Boundary |
| --- | --- |
| Evidence score with a cited line per requirement | It measures **verified evidence coverage of the job's requirements**, not a probability of job success. |
| Job-ad echo flag | A prompt to ask for a concrete example, not proof of anything. Calibrated on 799 real and 36 demo résumés. |
| Defences against hidden text and planted instructions | Strong where measured; vague claims with a verb still get partial credit (46%). The recruiter always sees the cited line. |
| Kafka queue and workers | At-least-once with idempotent skips. Measured on one machine, not under production load. |
| Bias audit | A diagnostic on synthetic data, not a guarantee of bias-free hiring. HireX never infers protected attributes. |
| Hiring decisions | Always made by people. HireX never rejects, shortlists or contacts anyone on its own. |
| Parsing | Text PDFs and DOCX. No OCR for scanned PDFs yet. |

**Privacy.** Résumé files and excerpts stay in the deployment's own MongoDB. Models receive résumé excerpts, never contact details. Withdrawing an application deletes the résumé copy and its analysis. Every person, company, email (`.test`) and phone number in the demo data is fictional.

## Run it locally

You need Docker, Python 3.12 with [`uv`](https://docs.astral.sh/uv/), and Node.js 20 or newer.

```bash
cp backend/.env.example backend/.env             # set HIREX_SERVICE_TOKEN; add any model key for AI features
cp frontend/.env.example frontend/.env.local     # same HIREX_SERVICE_TOKEN, plus a NEXTAUTH_SECRET
docker compose up -d mongo qdrant kafka
uv venv -p 3.12 backend/.venv && uv pip install -p backend/.venv/bin/python -r backend/requirements.txt
(cd frontend && npm ci --legacy-peer-deps)
(cd backend && .venv/bin/python -m demo.seed --reset)    # fictional companies, jobs, candidates, real analyses
./dev.sh                                                 # AI service :8000 · web :3000
(cd backend && for n in 1 2 3; do .venv/bin/python -m hirex.worker --name w$n & done)   # Kafka workers
```

Open <http://localhost:3000>. Recruiter `recruiter@tarang.test` · candidate `asha.verma@candidates.test` · password `HireX-demo-2026` (local demo data only). More accounts and scenarios: [`DEMO.md`](docs/DEMO.md). To replay Jake's story, `(cd backend && .venv/bin/python -m demo.seed_jake)` creates his account with no résumé; upload `backend/demo/resumes/jake_tailored.pdf`, then `jake.pdf`.

**Models.** Any of `GEMINI_API_KEY(S)`, `GROQ_API_KEY` or `OPENROUTER_API_KEY` (free models work) enables requirement extraction, the specialists, summaries, interview questions and the assistant. Providers are tried in `LLM_PROVIDERS` order. With no key, everything except the assistant still runs on deterministic fallbacks, marked `degraded`. Without `KAFKA_BOOTSTRAP`, analyses run in-process.

**Full Docker:** `docker compose --profile full up --build` (the embedding model is baked into the AI image).

**Deploying:** the live demo runs the AI service on AWS Lambda (analyses dispatched as asynchronous self-invocations), MongoDB Atlas for data **and** vectors (`VECTOR_STORE=atlas`), and the web app on Vercel, all in `us-east-1`. Steps, environment and costs: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

### Checks

```bash
cd backend && .venv/bin/python -m pytest -q tests        # 54 passed on 25 Dec 2026 (unit + live Mongo, Qdrant, Kafka)
cd frontend && npx playwright test                       # browser E2E against the running stack
cd backend && .venv/bin/python -m eval.run_benchmark     # controlled evidence-accuracy benchmark
cd backend && .venv/bin/python -m eval.run_comparison    # Plain AI vs HireX (needs a model key)
cd backend && .venv/bin/python -m fairness.run_audit     # needs requirements-fairness.txt
```

## API

The AI service also runs on its own as a REST API. Every `/v1` call carries `X-Service-Token: $HIREX_SERVICE_TOKEN`.

[![Plug it into your stack: POST /v1/resumes, POST /v1/applications/{id}/analyze (202, queued on Kafka), GET /v1/jobs/{id}/candidates, POST /v1/candidates/{id}/check.](docs/readme/shots/film-api.jpg)](docs/readme/shots/film-api.jpg)

| Method | Path | Does |
| --- | --- | --- |
| `POST` | `/v1/resumes` | Upload and parse a résumé into cited excerpts |
| `GET` | `/v1/resumes/{resume_id}` · `/file` | The parsed résumé, or the original file |
| `POST` | `/v1/jobs/{job_id}/index` | Extract and index a job's requirements |
| `GET` | `/v1/jobs/{job_id}/candidates` | Talent search across the company's résumés, re-ranked by coverage |
| `POST` | `/v1/applications/{app_id}/analyze` | Queue an analysis on Kafka (`202`) |
| `POST` | `/v1/applications/{app_id}/analyze/sync` | Run an analysis and wait for it |
| `GET` | `/v1/candidates/{user_id}/recommendations` | Jobs matched to a candidate's résumé, with reasons |
| `POST` | `/v1/candidates/{user_id}/check` | Check my résumé against one job |
| `POST` | `/v1/assistant/chat` | Grounded assistant; citations validated against its context |
| `GET` | `/v1/fairness/report` | Latest fairness audit |
| `GET` | `/health` | Mongo, Qdrant, embedding model, model providers, queue |

Contracts and examples: [`API.md`](docs/API.md).

## Find the code

| Path | Start here for |
| --- | --- |
| [`backend/hirex/agents.py`](backend/hirex/agents.py) | The LangGraph pipeline, specialists, quality gate, job-ad echo wiring |
| [`backend/hirex/evidence.py`](backend/hirex/evidence.py) | Verification rules, evidence tiers, scoring formula, job-ad echo |
| [`backend/hirex/llm.py`](backend/hirex/llm.py) · [`config.py`](backend/hirex/config.py) | Provider failover, schema repair, validated cache, settings |
| [`backend/hirex/queue.py`](backend/hirex/queue.py) · [`worker.py`](backend/hirex/worker.py) | Kafka producer, topics, consumer group, idempotent worker |
| [`backend/hirex/service.py`](backend/hirex/service.py) · [`api.py`](backend/hirex/api.py) | Ingestion, search, résumé check, assistant, REST routes |
| [`backend/eval`](backend/eval) · [`backend/fairness`](backend/fairness) | Every measurement in this README, and the AIF360 audit |
| [`backend/demo`](backend/demo) | Fictional dataset, résumé renderer, seeding, Jake's story |
| [`frontend/src/app/admin`](frontend/src/app/admin) | Recruiter pages: applications, applicant detail, analytics |
| [`frontend/src/app/dashboard`](frontend/src/app/dashboard) · [`components/jobs`](frontend/src/components/jobs) | Candidate dashboard, recommendations, Check my résumé, apply |
| [`frontend/src/app/api`](frontend/src/app/api) · [`lib/access.js`](frontend/src/lib/access.js) | Next.js routes and tenant checks in front of the AI service |
| [`docs`](docs) | Architecture, evaluation, fairness, verified claims, API, demo setup, models, deployment |
| [`video-production`](video-production) | How the demo film was made: capture scripts, HyperFrames build, voice |
| [`docs/readme`](docs/readme) | How the images on this page are made: [`shots.py`](docs/readme/shots.py) cuts them, [`figures.py`](docs/readme/figures.py) draws the collages |

**Working on this repo with an AI assistant?** Start with [`AGENTS.md`](AGENTS.md): layout, commands, invariants, and what not to change.

## Documentation

| Document | What it covers |
| --- | --- |
| [`ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Every component, from upload to cited score, with diagrams and design decisions |
| [`EVALUATION.md`](docs/EVALUATION.md) | All accuracy measurements, including rejected checks and limits |
| [`FAIRNESS.md`](docs/FAIRNESS.md) | The AIF360 audit: dataset, metrics, results and what they don't prove |
| [`CLAIMS.md`](docs/CLAIMS.md) | Every number HireX may quote, with its report and JSON key, and what not to claim |
| [`API.md`](docs/API.md) | REST contracts and the stored analysis format |
| [`DEMO.md`](docs/DEMO.md) | Demo accounts and scenarios |
| [`MODELS.md`](docs/MODELS.md) | Embeddings, model providers, and how model output is validated |
| [`DEPLOYMENT.md`](docs/DEPLOYMENT.md) | The live deployment on AWS Lambda, MongoDB Atlas and Vercel |

## Licence

Copyright 2025-2026 VirusHacks. All rights reserved. The code is public so judges and readers can evaluate it; reuse needs written permission. See [LICENSE](LICENSE).
