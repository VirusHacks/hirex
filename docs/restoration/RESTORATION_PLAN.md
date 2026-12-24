# HireX — Restoration Plan

Guiding decisions:

1. **Business logic moves into version-controlled code.** No external orchestrator.
2. **One new Python service** (`backend/`, FastAPI + LangGraph) owns everything ML. This covers parsing, embeddings, retrieval, the agent graph, the assistant and fairness. It reuses and hardens `gen-ed/backend`'s graph pattern and Gemini client.
3. **Next.js stays the product surface**, owning auth, tenancy and the UI. It calls the AI service with a shared service token; the browser never talks to the AI service.
4. **Local, reproducible infrastructure:** Docker Compose for MongoDB 7 and Qdrant. The embedding model is local (`all-MiniLM-L6-v2`, the notebook's model). Gemini is used only for reasoning steps, and every LLM step has a deterministic path.
5. **Minimal frontend change:** keep every page and its visual identity; replace mock data with real data.

## P0 — cannot start / core workflow broken
- Docker Compose (Mongo, Qdrant), `.env.example`, AI service skeleton with `/health`.
- Server-side résumé ingestion: validation, text extraction, sectioning, source excerpts, structured extraction without fabrication.
- Server-side analysis that writes `aiAnalysis` (backward-compatible shape plus evidence). The modal no longer calls dead endpoints or sends scores.
- Local résumé storage (replaces Cloudinary) with an authorised download route.
- Fix "My applications", `dbConnect` (secret logging, `process.exit`) and the sign-in dead call.
- Tenant guards on recruiter APIs (applications, company applications, AI assistant).
- Reproducible seed with fictional companies, jobs, candidates and PDF résumés.

## P1 — recruiter intelligence (differentiators)
- LangGraph graph: JD analysis ∥ profile extraction → evidence retrieval → parallel specialists → evidence verification (bounded retry) → synthesis → quality gate → deterministic scoring.
- Bidirectional retrieval in Qdrant: candidate → jobs (recommendations) and job → applicants (ranked by requirement coverage).
- Applicant detail: parsed résumé, requirement-by-requirement evidence, unverified requirements and interview questions in place of the mock data.
- Analytics page driven by real data.
- Grounded recruiter assistant with excerpt citations and prompt-injection handling.
- AIF360 fairness audit on a documented synthetic dataset, plus a name-swap counterfactual test of the live scorer.

## P2 — reliability, security, UX
- Remove dangerous legacy routes (`test-signin`, `application/*`); restrict the users API.
- Company and job ownership checks; schema enums aligned with the UI.
- Job card field mapping and pagination; duplicate-application guard (unique index).
- Analysis status (queued/processing/complete/failed) with polling and a retry button.

## P3 — demo polish
- Fairness summary surfaced in the docs and video-readiness notes.
- Résumé re-processing endpoint (changed-evidence scenario).
- Playwright screenshots for the readiness report.
