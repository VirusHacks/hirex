# Models and embeddings

## What was used where (verified)
| Model | Original status | Restored status |
|---|---|---|
| `all-MiniLM-L6-v2` (Sentence Transformers, 384-d) | notebook experiment | **production embedding model** (local, CPU, free) |
| BART summariser (`bart-large-cnn` fine-tuned on SAMSum) | notebook experiment | **not used**: summarising before matching discards the evidence we now cite |
| OpenAI `text-embedding-3-small` | deployed cosine service | replaced (key expired; local model is reproducible) |
| OpenAI `gpt-4o`/`gpt-4o-mini` | assistant, parser | replaced by Gemini (the user's existing keys) |
| Gemini `gemini-3.5-flash` → `-flash-lite` → `2.5-flash` fallback | – | requirement extraction, profile structuring, specialists, synthesis, assistant |
| Qdrant | notebook (cloud) | **production** (local Docker), two collections |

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

## LLM usage and safety
- Every LLM output is validated against a Pydantic schema, with one repair attempt, then falls back to deterministic logic (recorded in `modes`).
- Résumé text is wrapped as untrusted data, and system prompts forbid following embedded instructions. Instruction-like text is also detected deterministically and lowers reliability.
- Key rotation, retry with backoff, and model fallback come from gen-ed's client.
- Measured on 31 demo analyses with 4 running concurrently: median 88 s, p90 134 s, max 172 s, inflated by Gemini 503/429/timeouts.
  A single uncontended analysis took about 42 s.
