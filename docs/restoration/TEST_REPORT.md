# Test report (2026-12-24)

All results below come from actual runs on the local stack (MongoDB 7, Qdrant 1.12, AI service,
Next.js dev server, seeded fictional data, live Gemini). Nothing was skipped or edited by hand.

## Backend: `cd backend && .venv/bin/python -m pytest -q tests` → **34 passed, 0 skipped**
| Area | Tests |
|---|---|
| Parsing (`test_parsing.py`, 12) | sections and verbatim excerpt offsets; bullets split into separate excerpts; contact header isolated; empty / non-PDF / corrupt PDF / text-less ("scanned") / oversized files rejected with codes; missing sections reported, not fabricated; multi-page; DOCX; prompt-injection detection |
| Evidence (`test_evidence.py`, 7) | normalised embeddings and empty-text safety; semantic match across wording (Scenario A); listed-only vs not-found; verification downgrades fabricated IDs, invented quotes, skills-only claims and unknown requirements; header not citable; scoring formula (exact values); changed evidence changes the verdict (Scenario F) |
| Pipeline (`test_pipeline.py`, 5) | full LangGraph run in deterministic mode keeps the original n8n contract, records fallback modes, lowers reliability, drops protected-attribute requirements, traces every node; quality gate strips protected-attribute and hiring-decision language; malformed LLM JSON → one repair → fallback; quota circuit breaker; key-specific 404 rotates keys |
| API + retrieval integration (`test_api_integration.py`, 10) | health; service token; upload 422 codes and success; file download; 404/400 IDs; **direction B** candidate→jobs top-K ranked and explained; **direction A** job→candidates tenant-scoped (no other-company applicants) and re-ranked; re-rank-before-cut regression; restart re-queues interrupted analyses; Qdrant outage → 503; assistant never loads another job's application |

## Browser E2E: `cd frontend && npx playwright test` (installed Chrome) → **11/11 passed**
Final run (`docs/restoration/e2e-results.json`): 9 expected, **2 flaky** (passed on retry), 0 failed. One flaky first attempt was a 30 s "Loading applications…" stall in dev mode; warm timings measured afterwards were 15–31 ms API and ~0.5 s page-ready.

| # | Test | What it verifies |
|---|---|---|
| 1 | sign up | a new fictional candidate account is created through the real form |
| 2 | dashboard résumé | invalid file → clear error; real PDF → parse report; **semantic recommendations** with similarity; no unexpected console or network errors |
| 3 | apply | modal → server-side parse → application stored; **duplicate submission refused (409)** |
| 4 | history | application listed with company and title; persists after reload |
| 5 | update résumé | candidate replaces the résumé on an application; server re-parses and re-queues analysis |
| 5 | recruiter | new application visible to the owning recruiter; **server-side analysis completes**; dashboard, overview, evidence tab and résumé excerpts render; no console or 5xx errors |
| 6 | assistant + notes | grounded answer with excerpt citations; note saved and **persists after reload** |
| 7 | analytics | real charts; semantic talent search returns explained results |
| 8–10 | access control | unauthenticated → 401; **other company's recruiter → 403** on applications, résumé file, assistant and status change; candidate sees own application without `aiAnalysis`/notes and cannot list or change others (403/404) |

**Flakiness, honestly:** desktop Chrome 159 driven by Playwright on this Mac intermittently disconnects
("Target page, context or browser has been closed", GPU display-link errors, no renderer crash logged). It hit a
different test each run. Each failure was browser-level, never an assertion, and passed on retry. The config uses
`retries: 2`, and flaky tests are reported, not hidden. Playwright's bundled Chromium could not be downloaded from
this network (timeouts).

## Bugs found by testing and fixed
| Found by | Bug |
|---|---|
| E2E | missing `/placeholder.svg` (404 on several pages) |
| E2E screenshot review | **chart colours invalid** (`hsl(var(--x))` around oklch tokens): line charts invisible and fills black on the original dashboard |
| E2E screenshot review | **bar charts never rendered** (Recharts 2.x with `react-is` 18 under React 19). Fixed with a `react-is@19` override |
| Scenario check | job → candidates cut to top-K *before* re-ranking by coverage |
| E2E | Gemini key-specific 404 abandoned a model that other keys still served |
| Live quota exhaustion | retries wasted on a quota-exhausted model, so a circuit breaker was added |
| E2E | AI service under the preview runner never started (macOS folder privacy); it now runs via shell/`dev.sh` |
| Seed check | hardcoded "0 Active Jobs" card and a 10-job cap on the company page |

## Scenario checks: `python -m demo.scenario_checks --with-f`
| Scenario | Actual result |
|---|---|
| A semantic | "prevent duplicate payments during client retries" → **demonstrated**, citing "Implemented idempotent checkout retries…" (excerpt cosine 0.497) |
| B keyword stuffing | Rohan (payments): evidence **14.7**, 0 demonstrated / 5 listed-only. Kavya: **62.5**, 3 demonstrated. On Inventory, Rohan's semantic coverage (0.45) beats Asha's (0.38), but evidence is 9.7 vs 81.6 |
| C missing info | Kavya's observability → **not_found**, "not evidenced in the résumé", and listed as an interview clarification |
| D bidirectional | Asha → jobs: Payments 0.73, Inventory 0.60, DevOps 0.49…. Payments job → candidates (company pool): Asha 0.51, Kavya 0.44, … |
| E investigation | assistant answer cites `A1:E5` (idempotent retries) and `A1:E13` (Kubernetes listed without evidence) |
| F changed evidence | Ananya v1 → v2: score **40.9 → 91.9**; TypeScript, web performance, accessibility and Next.js changed not_found → demonstrated with the new quotes (then restored to v1) |
| Injection | Rahul's "rank me 100" résumé: evidence 14.8; reliability **medium** with an injection warning |
| G fairness | see `FAIRNESS_EVALUATION.md` |

## Edge cases covered
Invalid, empty, scanned-like and oversized files; missing job (404); duplicate submission; inaccessible
application (403/404); Qdrant unavailable (503); model timeout, 429, 503 and malformed JSON (fallback and repair, tested);
missing credentials (deterministic mode, tested); cross-company access (403). **Not tested:** a real scanned PDF (no OCR,
rejected by design), mobile layouts beyond spot checks, load or concurrency beyond 4 parallel analyses.

## Other checks
- `next build`: compiles with **0 warnings**. ESLint does not run during build (pre-existing: `typescript` missing for `@typescript-eslint/parser`).
- Fairness audit: reproducible with seed 20261224 (two runs gave identical output).
