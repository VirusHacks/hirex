# Final health report (2026-12-24)

## Acceptance checklist
### Application health
- [x] Frontend starts (`next dev`); production build compiles with 0 warnings
- [x] Backend starts (`uvicorn hirex.api:app`); `/health` reports Mongo, Qdrant, embeddings and LLM
- [x] Database connection works (local MongoDB 7; no secret logging; no `process.exit`)
- [x] Authentication works (credentials). OAuth needs provider keys (not configured)
- [x] Critical routes work (E2E 11/11)
- [x] No critical unhandled runtime errors (E2E asserts no console errors and no 5xx)

### Candidate experience
- [x] Onboarding (signup) · [x] résumé upload and parsing · [x] job discovery · [x] semantic recommendations
- [x] application submission (duplicates refused) · [x] history persists · [x] résumé replacement re-runs analysis

### Recruiter experience
- [x] Company and job management (ownership enforced, enums aligned, re-indexing on change)
- [x] Applicants appear with live analysis status · [x] analysis computed server-side from actual inputs
- [x] Charts use real data (mock analytics page, mock résumé, mock notes and fabricated progression chart removed;
      chart colour and React 19 bar-chart bugs fixed)
- [x] Applicant details, résumé download, notes · [x] grounded assistant with citations
- [x] Access boundaries enforced (E2E: 401/403 on cross-company and unauthenticated access)

### AI / ML
- [x] Embeddings (MiniLM, local) · [x] both retrieval directions tested (integration + E2E)
- [x] Agentic analysis functional and documented (diagram in FINAL_ARCHITECTURE) · [x] LLM outputs schema-validated
- [x] Missing evidence represented as "not evidenced" · [x] AIF360 audit implemented and documented, with limitations
- [x] No fabricated analysis; fallbacks are labelled; no unsupported performance claims in the new docs/README

### Demonstration readiness
- [x] Fictional demo data (3 companies, 8 jobs, 20 candidates, 31 analysed applications) · [x] reproducible seed and reset
- [x] Browser-verified core flows · [x] screenshots inspected · [x] scenarios A–G re-runnable (`demo.scenario_checks`)
- [x] Limitations documented (below and VIDEO_READINESS)

### Credibility (added after the judge review)
- [x] Landing page: invented statistics and fake testimonials removed; real product screenshot; truthful copy
- [x] Branding consistent (tab title, sign-in, navbars, footer); dead links removed or replaced with real pages
- [x] Accuracy measured: controlled benchmark and real-résumé agreement (ACCURACY_EVALUATION.md)
- [x] Reproducible scoring: validated-only LLM cache, temperature 0 with a seed, deterministic normalisation, provider escalation
- [x] Compliance basics: consent at apply, status audit trail, withdraw-and-delete, privacy and terms pages

### Maintainability
- [x] n8n workflow replaced by version-controlled code · [x] no dependency on expired personal webhooks
- [x] Env vars documented (`.env.example` ×2) · [x] startup commands documented (`dev.sh`, compose)
- [x] Backend in the repo · [x] no credentials in tracked or new files (scanned; `.env` files ignored)

## Remaining issues and blocked items
| Item | Impact | Notes |
|---|---|---|
| LLM quota | live analysis speed and quality; assistant availability | Gemini `3.5-flash` hit its daily quota on all 8 keys; Groq and OpenRouter (free models) now take over automatically. Median live analysis 13 s; 0 of 31 demo analyses degraded |
| ngrok token in committed notebook | security | cell 94 of `backend/hire_delhi.ipynb` (public history). **Revoke it**; history was not rewritten |
| Copied Gemini keys | credential hygiene | the keys from gen-ed now also live in `backend/.env` (ignored). Rotate them if gen-ed's keys are ever exposed |
| E2E browser flakiness | test noise | desktop Chrome under Playwright disconnects intermittently; retries report it |
| Analysis latency | UX | median 13 s, p90 29 s live (v2.1); cached re-runs are instant |
| No OCR | scanned PDFs rejected with a clear message | by design for now |
| In-process background tasks | lost on crash | re-queued automatically on restart (tested) |
| MiniLM recall | deterministic mode under-credits | documented; harness ready to evaluate stronger models |
| OAuth providers, company logo upload (Cloudinary) | unavailable without keys | email/password sign-in works; logos optional |
| ProfileForm (rich profile editing) | edits outside the schema are still dropped | the candidate résumé flow moved to the dashboard; full profile editing not rebuilt |
| Accuracy vs humans | unknown | only synthetic ground truth and GPT-4o labels so far; a recruiter-labelled set is future work |
| Transferable skills | under-credited | "related" detection is weak (about 10% on the benchmark); shown as interview clarifications |
| Education matching | over-credited on real résumés | no field-of-study check yet |
| LLM sensitivity | about ±1 point on borderline verdicts when unrelated lines are added | mitigated by caching and evidence review |
| Job sidebar filters | partially functional | `q`, type and level filters work via the API; some sidebar options are still empty |
| ESLint | not running | pre-existing missing `typescript` dev dependency |
| AI preview server | macOS folder privacy blocks the IDE preview runner from Python in ~/Desktop | run via `./dev.sh` or a shell |
| Git | nothing committed | all work is in the working tree for review |

## Assessment
**Ready for a professional demonstration**, with one condition: check Gemini quota on recording day (or show the stored
analyses, which need no LLM). The recruiter intelligence (evidence, verification, explanations, retrieval, fairness
audit) is genuine computation over fictional data, and it is reproducible and tested.
