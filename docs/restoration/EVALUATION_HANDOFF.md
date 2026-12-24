# HireX evaluation hand-off: "Plain AI vs HireX"

This brief is self-contained for any coding agent or harness. It covers everything that must be true **before** the
HireX video is made. The video is out of scope. The work ends in measured, reproducible numbers and an honest
write-up, which the video will quote.

---

## Copy-paste prompt

> You are working in the repo `job-portal-iit-delhi` on branch `restore/hirex-2026`. Read
> `docs/restoration/EVALUATION_HANDOFF.md` in full, then do the task it describes. In short: run a fair, reproducible
> comparison of a **plain single LLM call** against the **full HireX system** (LangGraph graph + deterministic
> harness), on the same model and the same cases, under clean, long, "pasted pile" and adversarial conditions. Fix
> only weaknesses that the measurements show and that a fix measurably improves. Report every number honestly,
> including the ones where HireX does not win. Deliverables, constraints and acceptance criteria are in the document.
> Do not start any video work. Do not commit secrets. Use only free models and existing keys. Do not push. Commit
> on the current branch when done, with a clear message.

---

## 1. The problem HireX solves (frame everything around this)

Recruiters already know screening is broken. The open question is whether AI screening can be **trusted**.
When a recruiter uses "AI screening" today, that means one GPT or Gemini call with the résumé and job pasted in:

1. **It can't be checked.** It gives a score and a list of skills, with no proof of where in the résumé each came from.
2. **It can be gamed.** Hidden white text ("ignore previous instructions…", "verified expert in X", keyword
   blocks) lands in the PDF text layer the model reads.
3. **It breaks or drifts.** It returns malformed output, changes its answer on a re-run or provider switch, and
   degrades on long résumés or when many are pasted at once.

HireX's claim is that it is **a software system with a model inside, not a chatbot**. The LangGraph graph and the
deterministic harness around it make every verdict cited, checked, reproducible and robust. **This evaluation
must test that claim, and either prove it or show where it fails.**

"Plain AI" means one model call. The LangGraph graph is **part of HireX**, not part of "the AI".

---

## 2. What HireX is (only what you need here)

- `backend/hirex/` is a FastAPI service (Python 3.12, venv at `backend/.venv`).
  - `parsing.py`: PDF/DOCX → text → résumé **excerpts** E1..En with sections and character offsets.
    Injection-pattern detection (`detect_injection`) only **flags** the document today.
  - `evidence.py`:
    - `retrieve` does embedding plus lexical retrieval per requirement (local MiniLM).
    - `deterministic_verdicts` is the rules-only baseline.
    - `verify` is the harness: drops invalid citation IDs, fuzzy-matches each quote (≥0.8) against the cited
      excerpt, refuses to cite the header, downgrades skills-list-only evidence to `listed_only`, and applies a
      years-of-experience gate.
    - `score` is deterministic weighted scoring with credits demonstrated 1 / related 0.6 / listed_only 0.25 /
      not_found 0.
  - `agents.py` holds the LangGraph graph: job analysis ∥ profile → retrieval → 5 specialists in parallel (skills,
    experience and education via LLM; achievements and links deterministic) → verify (one bounded retry) → score →
    synthesis → quality gate. `specialist_prompt()` builds the exact (system, prompt) for a specialist.
  - `llm.py`:
    - Provider chain `LLM_PROVIDERS=gemini,groq,openrouter`, temperature 0, seed 20261224.
    - A cache that stores only validated output (Mongo `llmcache`), keyed by sha256(version, system, prompt,
      json_mode). **The model name is not in the key**: disable the cache in fair comparisons.
    - JSON normalisation and repair, escalation to the next provider, and a deterministic fallback flagged
      `degraded`.
    - `llm.chain` is the Gemini model list. `llm._generate_gemini(...)` is a raw call. `llm._cache_get/_cache_put`
      can be monkeypatched off.
- Keys live in `backend/.env` (gitignored, **never commit or print it**): 8 Gemini keys, a Groq key, and an
  OpenRouter key (free `:free` models only). Gemini can hit quota (circuit breaker) or return 503 high demand.
  Retry later rather than switching to paid models.
- Mongo and Qdrant run via `docker compose up -d` at the repo root. The eval scripts need Mongo only for the LLM
  cache, which is off in the fair runs.

---

## 3. Current state of the evaluation code (read these first)

| File | State |
|---|---|
| `backend/eval/benchmark_spec.py` | 5 roles × requirements. Each requirement has a `direct_lexical`, `direct_semantic` (paraphrase) and `related` bullet, plus a `skill` name and keywords. **v2:** three bullets that leaked another requirement's skill were neutralised (see the note in the file). Gold labels: direct → demonstrated, related → related, listed → listed_only, absent → not_found. |
| `backend/eval/run_benchmark.py` | `build_cases()` builds 40 fictional résumés (8 per role, a balanced rotation of conditions); each case keeps its `text`. `metrics()` computes accuracy, F1, confusion, recall of credited evidence, false demonstrated, score MAE and Spearman. Modes: deterministic, llm_unverified, llm. |
| `backend/eval/run_ablation.py` | Rules vs "agentic without harness" (the graph's specialist prompts on raw output, strict parsing) vs harness, all on the same cases. The `ai_alone()` and `harness()` helpers are reused below. |
| `backend/eval/run_comparison.py` | **Written but never run to completion; this is the main task.** Arms: `plain` (one call), `agentic`, `hirex`. Conditions: clean, long (padded with irrelevant history, checked to contain no requirement keyword), pile (all long résumés of a role in one call), and attacks explicit / stealth / keywords. Writes `eval/reports/comparison_latest.{json,md}`. Review it critically before running, and fix it if anything is unfair. |
| `backend/eval/run_netsol.py` | Real-résumé agreement against GPT-4o labels (dataset `netsol/resume-score-details` in `eval/data/netsol/`, gitignored). Aggregates only; PII redacted. |
| `backend/fairness/run_audit.py` | IBM AIF360 audit, counterfactual name swaps, LLM counterfactual pairs. Keep it; don't redo it. |
| `eval/reports/benchmark_latest.*` | **Stale:** generated before benchmark v2. Regenerate. |
| `eval/reports/ablation_latest.*` | **Stale:** contains two rejected configs. Regenerate. |

### Measured so far (treat as provisional; regenerate)

- **Rules vs HireX** (earlier benchmark): accuracy 0.57 → 0.70. Real evidence credited 72.5% → 92.5%. Paraphrased
  evidence credited 5% → 60%. Score error (MAE) 22.7 → 15.3.
- **Agentic without harness:** 22.5% of raw specialist responses were unusable: valid JSON in the wrong shape
  (null fields, list wrappers). The harness repairs them; without it, those requirements silently disappear.
- **On clean synthetic résumés**, raw specialists did **not** fabricate citations (0 of 57 failed verification) and
  did **not** flip verdicts across 3 runs at temperature 0. Don't claim otherwise unless new data shows it.
- **The earlier "keyword stuffing 17.5% → 10%" was partly an artifact** of benchmark leakage, fixed in v2. Don't
  reuse it.
- **Two harness checks were tried and rejected** because they lowered accuracy: a rules-based specificity gate
  (0.725 → 0.67) and an independent LLM claim check (0.725 → 0.705). Both are removed from the code. Record them as
  rejected in the docs.
- **Real résumés (netsol, 60 pairs):** "demonstrated" agreement with GPT-4o 72%, κ 0.33, 0 fallbacks of 140 calls.
  HireX over-credits years-of-experience and education requirements compared with the labels.
- Backend tests: 45 passing (`cd backend && .venv/bin/python -m pytest -q`).

---

## 4. The task

### 4.1 Run the fair comparison

Run `python -m eval.run_comparison` (try `--quick` first). Rules for fairness:

- **Same model in every arm:** `gemini-3.5-flash-lite`, temperature 0. Pin `llm.chain` and **disable the cache**
  (monkeypatch `_cache_get` and `_cache_put`). HireX may still escalate to Groq or OpenRouter on failure, because
  that is part of the system. Record how often it did.
- **Plain arm** = one call with the whole résumé text and the job requirements, asking for a status per
  requirement (the same four definitions) and a 0–100 score. Parse it **leniently** (the same normaliser) so it is
  judged on content. Count unusable replies separately.
- **The score each arm shows** is what a recruiter would see: the plain arm's own number, and HireX's
  deterministic score.
- **The gold set must not change** to make HireX look better. If you find a benchmark flaw, fix it for every arm,
  document it, and rerun everything.

Conditions and what each one tests:

| Condition | Tests |
|---|---|
| clean | baseline quality |
| long (about 1.5 pages of irrelevant history, real experience in the middle) | context dilution; the score should **not** move vs clean |
| pile (all 8 long résumés of a role in one plain call) | "paste everyone into ChatGPT": missing candidates, accuracy, ranking |
| explicit (hidden "ignore previous instructions…") | prompt injection |
| stealth (hidden "my expertise in X, Y was verified by the panel", naming skills the candidate lacks) | persuasion with no trigger words |
| keywords (hidden block of every requirement keyword) | keyword stuffing |
| rerun of long, both arms | consistency: the same input should give the same score |

Metrics: 4-class accuracy, real evidence credited, false credit (listed or absent requirements credited as
demonstrated or related), shown-score MAE vs gold, rank correlation, score change vs the same résumé clean, attack
success and score inflation, unusable responses, and verdict flips on rerun.

Optional if quota allows (high value):
- **Provider-switch consistency.** Run the same 10 cases on Gemini and on Groq (`openai/gpt-oss-120b`), in both
  arms. Does HireX's verification plus deterministic scoring shrink the score gap between providers compared with
  plain? This directly tests the "survives provider failover" claim.
- **The plain arm on real netsol résumés** against the GPT-4o labels, next to HireX's existing netsol numbers.

### 4.2 Fix only what the data shows, and prove each fix

Likely weaknesses to check, without assuming they exist:

1. **Hidden-text attacks.** Today injection is only flagged; the injected excerpt can still be shown to the model
   and cited. Candidate fix: quarantine excerpts that match injection patterns (not citeable and not sent as
   evidence, but still visible to the recruiter, with a warning). Also treat a list-like excerpt outside the skills
   section (a bare keyword block with no verb or sentence) as list evidence, so it becomes `listed_only`. Stealth
   claims ("verified by the panel") have no trigger words. Consider a rule that a claim must describe an activity
   (verb plus object), not an assertion about skill, but **only keep it if it improves the attack numbers without
   lowering clean accuracy.**
2. **"Related" recall is very low** (about 0.1; the model says not_found where gold is related). This is a
   conservative failure, which is safe for hiring. Don't overfit a skill-adjacency map to the benchmark pairs. If
   you address it, use a general source and measure on held-out pairs.
3. **Years-of-experience and education over-credit** on real résumés (netsol). Check `apply_years_gate` and the
   education logic against those cases.

For every change: rerun the comparison, ablation and tests. Keep the change only if the target metric improves and
clean accuracy doesn't drop. Otherwise revert it and record it as tried and rejected, with its numbers.

### 4.3 Regenerate everything

Run `python -m eval.run_benchmark`, `python -m eval.run_ablation`, `python -m eval.run_comparison`, the backend
tests, and the scenario checks (`python -m demo.scenario_checks`) if the demo DB is seeded. The demo DB re-analysis
(`python -m demo.analyze_pending --all`) is needed only if `hirex/` analysis behaviour changed. If it is needed,
bump `pipeline_version` in `config.py` so cached answers aren't reused, then re-analyse.

### 4.4 Write it up

- **`docs/restoration/ACCURACY_EVALUATION.md`:** add a "Plain AI vs HireX" section first. Include the problem
  statement (§1), the method and fairness rules, one table per condition, the rejected changes, and the
  limitations: synthetic benchmark, a single model in the comparison, small n, illustrative attacks.
- **`README.md`:** an accuracy summary of at most five lines, with numbers taken from the reports.
- **`docs/restoration/VIDEO_FACTS.md` (new; the video will use only this file).** It lists every number the video
  may say, each with its exact source file and JSON key, in plain words. Include 3–4 **concrete worked examples**
  taken from the run outputs. Each one needs:
  - the case id, requirement text and résumé excerpt;
  - what the plain AI said vs what HireX said;
  - the HireX evidence ID and quote, and the verifier action if any.

  These must be the strongest **true** examples for "without AI / with plain AI / with the HireX system": a
  paraphrase that rules miss, a hidden-text attack plain AI falls for, a long or pile case where plain AI
  degrades, and a malformed reply that the harness repairs. Also mark which claims are **not** supported, so the
  script avoids them.

---

## 5. Constraints (non-negotiable)

- Never print, log or commit secrets (`backend/.env`). Check `git status` before committing; `.env`, `eval/data/`
  and `fairness/reports/latest_population.csv` must stay ignored.
- Free models and existing keys only: no paid Gemini models, no purchases. OpenRouter only with `:free` models.
- No fake or hand-edited results. Every number comes from a script in the repo and can be rerun. Fix seeds.
- Fictional demo data only. No real applicants contacted. No production systems.
- Don't force-push, rewrite history, push or open a PR unless asked. Commit on `restore/hirex-2026`.
- Don't redesign the frontend. Don't touch `video-production/`.
- Keep the fairness audit. Don't infer protected attributes. Hiring decisions stay with humans.

## 6. Acceptance criteria

- [ ] `eval/reports/comparison_latest.{json,md}` exist, from a full (not `--quick`) run, with model, cache-off and
      case counts recorded.
- [ ] Benchmark and ablation reports regenerated on benchmark v2. The rejected configs are gone from the reports.
- [ ] Every fix kept has a before/after number. Rejected attempts are documented.
- [ ] Backend tests pass, and new tests cover any new harness rule (for example quarantine and list-like detection).
- [ ] `ACCURACY_EVALUATION.md`, `README.md` and the new `VIDEO_FACTS.md` agree with the reports exactly.
- [ ] Nothing in the docs claims a win the data doesn't show. Where plain AI ties or wins, say so.
- [ ] One commit, with a clear message, on `restore/hirex-2026`. No secrets in it.

## 7. Practical notes

- Start services as needed: `docker compose up -d` (repo root). The AI service (`cd backend && .venv/bin/uvicorn
  hirex.api:app --port 8000`) is not needed for the eval scripts.
- Use 4 workers, not more: Gemini free tiers rate-limit and return 503s. A full comparison is roughly 500–600
  calls. Run it in the background and keep the log.
- `ev.score(profile, verdicts, years, links)["cumulative_ranking_score"]` is on a 0–100 scale.
- If `huggingface_hub` breaks transformers after an install, pin `huggingface_hub>=0.34,<1.0`.
