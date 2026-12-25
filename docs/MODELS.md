# Models and embeddings

## Models in use
| Model | Role |
|---|---|
| `all-MiniLM-L6-v2` (Sentence Transformers, 384-d) | embedding model for excerpts, résumés and jobs (local, CPU, free) |
| Gemini `gemini-3.5-flash` → `-flash-lite` → `2.5-flash` | requirement extraction, profile structuring, specialists, synthesis, assistant |
| Groq and OpenRouter free models | failover providers, tried in `LLM_PROVIDERS` order |
| Qdrant (local) or MongoDB Atlas Vector Search (deployed) | vector index, two collections: jobs and applications |

Summarising a résumé before matching was considered and rejected: it discards the lines the analysis must cite.

## Embedding pipeline
- Vectors are L2-normalised, so dot product equals cosine. Empty text gives a zero vector, which is excluded from means.
- **MiniLM truncates at 256 word pieces**, so whole résumés are never embedded as one string. Each
  résumé is split into bullet-level excerpts. The document vector is the normalised mean of excerpt
  vectors, with the contact header excluded.
- Excerpt vectors are stored with the résumé (`chunkVectors`) together with `embeddingVersion`
  (`model@dim`). Qdrant payloads carry the same version. `POST /v1/admin/reindex` rebuilds the
  indexes, and `ensure_collections` recreates a collection if the dimension changes.
- Job vectors are the mean of the title, requirement and responsibility embeddings.

## Section-level matching (why it exists)
Requirement ↔ excerpt similarity is what makes explanations possible ("this requirement matched this
bullet"). It powers:
- `retrieve()`: candidate excerpts and a proposed tier per requirement (lexical plus semantic);
- **requirement coverage**: the weighted mean of each requirement's best excerpt cosine. It is used to
  re-rank retrieval and is shown to recruiters as *Semantic match*.

## Threshold check (`python -m scripts.calibrate_thresholds`, 24 hand-labelled pairs)
| label | n | mean | min | max |
|---|---|---|---|---|
| direct | 10 | 0.517 | 0.149 | 0.753 |
| related | 8 | 0.269 | 0.188 | 0.384 |
| unrelated | 6 | 0.020 | −0.080 | 0.150 |

The tier thresholds (`demonstrated ≥ 0.55`, `related ≥ 0.42`) are **precision-first**: no unrelated
pair crosses them, but several genuine matches score 0.15–0.41 (for example "LCP 4.1s → 1.9s" against
"web performance" scores 0.149). Recall comes from lexical/alias matching and the LLM specialists, which see
every excerpt, while the verifier stops unsupported claims. **Deterministic-only mode is therefore
conservative and under-credits candidates.** Thresholds were not tuned to any demo candidate.

Future work: evaluate a stronger embedding model (e.g. `bge-base-en-v1.5`, 768-d) with the same
harness. Changing `EMBEDDING_MODEL` followed by a reindex is supported.

## Determinism harness (pipeline v2.1)
The model does the judgement; code makes it reproducible and safe:
- **Content-addressed cache:** every judging call is keyed by the exact system prompt, user prompt, mode and pipeline version (Mongo
  `llmcache`). An unchanged résumé and job always produce the same verdicts and score, across runs and restarts. **Only outputs that pass
  schema validation are cached**, and cached entries are re-validated on read, so a bad response is never replayed.
- **Temperature 0 and a fixed seed** for every judging call.
- **Deterministic normalisation** of harmless format slips (null strings, one-element list wrappers, bare lists, trailing commas) before
  validation, then one repair prompt, then **escalation to the next provider**, and only then the rules-based fallback.
- **Truncation guard:** responses cut off by the token limit (`MAX_TOKENS` / `length`) are retried. The output floor is 8,192 tokens because
  Gemini 3 "thinking" tokens count against it.
- **Deterministic steps:** retrieval, verification, scoring, quality gate, links and (since v2.1) achievements. Only requirement extraction,
  résumé structuring, the evidence specialists, synthesis and the assistant use a model.
- **Cross-check:** model verdicts are compared with the independent retrieval signal; unsupported upgrades and missed keyword evidence are
  flagged for review and lower reliability.
- **`degraded` flag:** an analysis where any model step fell back to rules is marked, and `python -m demo.analyze_pending --degraded` re-runs
  them when providers recover. On 2026-12-24 all 31 demo analyses ended non-degraded.

## Provider chain
`LLM_PROVIDERS=gemini,groq,openrouter` (configurable). Each provider is used only if its key is set:
| Provider | Models (configurable) | Notes |
|---|---|---|
| Gemini (8 keys) | `gemini-3.5-flash` → `3.5-flash-lite` → `2.5-flash` | key rotation, quota circuit breaker (10 min), key-specific 404 rotation |
| Groq | `openai/gpt-oss-120b` → `qwen/qwen3.8-27b` | OpenAI-compatible API |
| OpenRouter | `nvidia/nemotron-3.5-super-vl:free` → `nvidia/nemotron-3-ultra-550b-a55b:free` | **free models only**, so no credits are spent |
| xAI Grok | `grok-3-mini` (default) | supported, no key configured |
Only free tiers are used: OpenRouter's `:free` models and the free quotas of Gemini and Groq.

## LLM usage and safety
- Every LLM output is validated against a Pydantic schema, with one repair attempt, then falls back to deterministic logic (recorded in `modes`).
- Résumé text is wrapped as untrusted data, and system prompts forbid following embedded instructions. Instruction-like text is also detected deterministically and lowers reliability.
- Key rotation, retry with backoff, and model fallback are built into the client (`llm.py`).
- Latency (31 demo analyses, pipeline v2.1, 3 concurrent, Gemini primary partly out of quota): **median 13.3 s, p90 29.4 s, max 33.8 s**.
  Under v2.0 (no truncation fix or provider fallback) the median was 88 s. Re-analysing an unchanged résumé is served from the cache.
