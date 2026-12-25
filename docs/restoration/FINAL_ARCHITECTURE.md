# HireX: final architecture (restored, December 2026)

Provenance legend: **[R]** recovered from the original project · **[E]** previously experimental (notebook),
now productionised · **[G]** adapted from the sibling gen-ed project · **[N]** newly built in this restoration.

## 1. Overall system

```mermaid
flowchart LR
  subgraph Browser
    C[Candidate pages R]:::r
    RC[Recruiter dashboard R]:::r
  end
  subgraph Next["Next.js 15 (frontend/)"]
    AUTH[NextAuth + access guards N]
    API[/API routes R, hardened N/]
  end
  subgraph AI["HireX AI service (backend/hirex, FastAPI) N"]
    PARSE[Résumé ingestion N]
    GRAPH[LangGraph analysis G+N]
    RET[Bidirectional retrieval E]
    ASSIST[Grounded assistant N]
  end
  MONGO[(MongoDB 7: users, companies, jobs, applications, resumedocs)]
  QD[(Qdrant: hirex_jobs, hirex_applications) E]
  FS[(Local résumé storage N)]
  EMB[all-MiniLM-L6-v2, local E]
  LLM{{LLM chain: Gemini → Groq → OpenRouter, behind a cache + validation harness N}}
  C & RC --> AUTH --> API
  API -- X-Service-Token --> PARSE & GRAPH & RET & ASSIST
  API --> MONGO
  PARSE --> FS & MONGO & EMB
  GRAPH --> MONGO & EMB & LLM
  RET --> QD & EMB
  ASSIST --> MONGO & LLM
  classDef r fill:#e8f4ff,stroke:#3b82f6;
```

**Decision: one Python service, not microservices.** ML, embeddings and LangGraph are Python-native.
Next.js keeps auth, tenancy and UI. Kafka, Redis and Kubernetes were rejected as unneeded at this
scale. Analysis runs as a FastAPI background task with status polling. *Limitation:* in-process
tasks are lost if the service restarts mid-analysis. The application stays `processing` and the
recruiter can press **Re-run analysis**. A durable queue is future work.

## 2. Résumé ingestion

```mermaid
flowchart TD
  U[Upload PDF/DOCX] --> V{validate: size ≤5MB, magic bytes}
  V -- bad --> E422[422 + code]
  V --> X[pypdf layout extraction] --> F{text < 200 chars?}
  F -- yes --> P[pdfplumber fallback]
  F -- no --> N[normalise]
  P --> N
  N --> T{text < 80 chars?} -- yes --> S[422 no_text: scanned or empty, OCR unsupported]
  T -- no --> SEG[heading-based sectioning → bullet excerpts E1..En with char offsets]
  SEG --> INJ[prompt-injection scan] & LNK[link extraction] & RPT[confidence + warnings]
  SEG --> EMBED[excerpt embeddings; header excluded] --> STORE[(resumedocs + file by sha256)]
```

Nothing is inferred, and missing sections are reported. Every later citation points to an excerpt ID
whose text is a verbatim slice of the document.

## 3. Job description analysis (Agent 1)
Gemini extracts atomic requirements (kind, required or preferred, keywords). The **job form's listed
skills are always kept**. Requirements touching protected attributes (age, gender…) are removed.
Output is cached on the job by content hash. If the LLM fails, a deterministic splitter is used
instead (preferred-marker regex, education regex).

## 4. Candidate → job retrieval (direction B)

```mermaid
flowchart LR
  R[latest résumé docVector] --> Q[Qdrant hirex_jobs top-K, is_active=true] --> X[per-job requirement coverage: best excerpt per requirement] --> UI[Recommended for you: similarity, top matches, least-evidenced requirements]
```

## 5. Job → candidate retrieval (direction A)

```mermaid
flowchart LR
  J[job vector] --> Q[Qdrant hirex_applications filter company_id or job_id, top max 50 or 5·K] --> D[dedupe by candidate] --> RR[re-rank by requirement coverage] --> UI[Semantic Talent Search with explanation per result]
```
The tenant filter is mandatory. Re-ranking by coverage exists because the fairness audit showed
mean-pooled similarity under-ranks résumés containing extra non-job lines.

## 6. Agentic analysis graph (as implemented)

```mermaid
flowchart TD
  S((start)) --> AJ[analyze_job<br/>Agent 1 · LLM, cached]
  S --> EP[ensure_profile<br/>LLM structuring, cached by sha256]
  AJ --> RE[retrieve_evidence<br/>deterministic: lexical + semantic]
  EP --> RE
  RE --> SK[assess_skills<br/>Agent 2 · LLM]
  RE --> EX[assess_experience<br/>Agent 3 · LLM + relevant projects]
  RE --> ED[assess_education<br/>Agent 4 · only if JD requires it]
  RE --> AC[assess_achievements<br/>deterministic: quantified outcomes]
  RE --> LK[assess_links<br/>deterministic, unverified]
  SK & EX & ED & AC & LK --> VE{verify_evidence<br/>Agent 5 · deterministic}
  VE -- ">20% serious failures and no retry yet" --> SK & EX & ED
  VE --> SC[score<br/>deterministic formula]
  SC --> SY[synthesize<br/>Agent 6 · LLM over verified findings]
  SY --> QG[quality_gate<br/>Agent 7 · deterministic]
  QG --> END((persist))
```

- **Typed shared state** (`AnalysisState`). The parallel superstep runs the five specialists concurrently. A `trace` reducer records node, duration and mode.
- **Verification rules:** evidence IDs must exist (the header is not citable); quotes must fuzzy-match the cited excerpt (≥80%); claims without evidence become `not_found`; demonstrated or related claims citing only skills/certification lists become `listed_only` (keyword-stuffing guard); unknown requirements are dropped.
- **Scoring:** credit is demonstrated 1.0, related 0.6, listed_only 0.25, not_found 0, with required items weighted 1.0 and preferred 0.5. Cumulative weights are experience 0.45, skills 0.35, education 0.10 (only if required), achievements 0.10. Links are excluded. *This is evidence coverage, not a prediction.*
- **Quality gate:** removes strengths that lack evidence IDs, contradictions, protected-attribute and hiring-decision sentences; checks schema and numeric ranges; rates reliability from parse confidence, fallback modes, correction count and injection flags.
- **Why not seven LLM calls:** verification, scoring, achievements and quality are deterministic, which makes them cheaper, testable and reproducible. A typical analysis makes 2–3 LLM calls (skills, experience, synthesis; education only when required), plus 1 per new job and 1 per new résumé, both cached.
- **Determinism harness:** a validated-only response cache, temperature 0 with a fixed seed, deterministic format normalisation, one repair, escalation to the next provider, then a rules fallback marked `degraded`. See MODEL_AND_EMBEDDING_NOTES.

## 7. Application lifecycle

```mermaid
sequenceDiagram
  participant B as Candidate browser
  participant N as Next.js
  participant A as AI service
  participant M as MongoDB
  B->>N: POST /api/jobs/:id/applications (file + contact)
  N->>N: auth, job open?, duplicate? (also unique index)
  N->>A: POST /v1/resumes
  A-->>N: résumé id + parse report (422 if unusable)
  N->>M: Application {status: pending, analysisStatus: queued}
  N->>A: POST /v1/applications/:id/analyze (202)
  A->>M: processing → aiAnalysis, cosine, complete | failed + error
  Note over N,B: recruiter page polls every 4–5 s and shows Analysing / Failed with retry
```

## 8. Recruiter assistant context
Next.js verifies that the caller owns the job. The AI service loads only applications **with
`job == job_id`**, plus the job's requirements, stored analysis, the 10 excerpts most similar to the
question and the skills excerpts. Excerpts are tagged `A1:E7` and citations are validated against the
context. When no application is selected, it uses the top 3 analysed applicants of that job. Résumé
text is marked untrusted, and injection-flagged résumés are called out.

## 9. Fairness evaluation workflow
See `FAIRNESS_EVALUATION.md`. In short: a separate script generates a synthetic population with
equal qualification, scores it with the production evidence/embedding layer, computes AIF360 metrics
with bootstrap CIs and name-swap counterfactuals, and demonstrates Reject Option Classification.
It is never run on real applicants or used to score individuals.

## 10. Error handling and recovery
| Failure | Behaviour |
|---|---|
| Invalid, empty, scanned, encrypted or oversized file | 422/413/415 with a specific message; no application created |
| Duplicate submission | 409 (route check plus unique index) |
| Gemini 429/5xx/timeout/quota | key rotation, backoff, model fallback, quota circuit breaker; then the next provider (Groq, OpenRouter); then a deterministic node (recorded in `modes`, `degraded: true`) |
| Malformed or truncated LLM JSON | deterministic normalisation; truncation retry; one repair prompt; escalate to the next provider; then deterministic fallback. Invalid output is never cached |
| Qdrant down | retrieval endpoints return 503; analysis still completes (indexing skipped, logged) |
| AI service down | Next returns 503 with a clear message; the application is marked `failed`, retry available |
| Mongo down | health reports `degraded`; Next `dbConnect` errors without killing the server |

## 11. Job queue on Kafka (2.3)
`POST /v1/applications/{id}/analyze` publishes an event to `hirex.analysis.requests` (key = application id, 6
partitions; idempotent producer, acks=all, flushed before the 202). Worker processes (`hirex/worker.py`) form the
consumer group `hirex-analysis-workers`, run `service.analyze_application`, commit the offset only after the result is
saved (at-least-once) and publish `hirex.analysis.completed`. A redelivered request for an application analysed after
the request was made is skipped. On API restart, interrupted analyses are re-published. If Kafka refuses a request the
API analyses in-process rather than dropping it; without `KAFKA_BOOTSTRAP` everything runs in-process.
Throughput (`eval/run_queue_benchmark.py`): 12 real analyses, 1 worker 150.5 s, 3 workers 38.2 s.
LLM answers are cached per **prompt version** (`settings.prompt_version`), not pipeline version, so deterministic
post-processing changes do not invalidate model answers.

## 12. Job-ad echo flag (2.3)
`evidence.jd_echo` marks work/summary lines that share a three-content-word phrase distinctive to the job ad (absent
from every other ad). Flags attach to requirements whose evidence relies on those lines, add an interview
clarification, and at two or more lines add a reliability note. The score is unchanged: echo is a reason to ask, not
proof. Base rate on 799 real résumés vs their own ads: 93.2% zero lines, 4.6% one, 2.1% two or more
(`eval/run_jd_echo.py`).

## 13. Candidate résumé check (2.3)
`POST /v1/candidates/{id}/check` runs the same graph on the candidate's own profile résumé against one job and returns
per-requirement status, cited line, job-ad echo and an honest tip; stored per (résumé, job, pipeline version).

## Component rationale (short)
| Component | Problem | Alternatives considered | Why chosen | Limits |
|---|---|---|---|---|
| FastAPI service | n8n gone; ML in Python | Next.js-only (no Python ML), local n8n (no workflow export) | version-controlled, testable | single process |
| LangGraph | multi-step agentic flow with retry | plain functions | explicit graph, parallel superstep, conditional retry, trace | no checkpointing (not needed; idempotent re-run instead) |
| MiniLM + Qdrant | reproducible retrieval | OpenAI embeddings, FAISS | original notebook choice, free, local; Qdrant gives filtering and persistence | 256-token limit; modest recall |
| Gemini | reasoning steps | OpenAI (no key), local LLM | user's existing keys; gen-ed client already hardened | external dependency, 503 spikes, latency |
| Deterministic scoring | explainable, stable numbers | LLM scores (n8n, gen-ed) | auditable formula, unit-tested | coarse credit levels |
