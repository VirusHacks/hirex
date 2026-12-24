# Missing backend analysis: what n8n did, and what replaced it

## Evidence available
No workflow exports, execution logs or prompts survived. The n8n Cloud instance
(`hirexdelhi.app.n8n.cloud`) answers **404 "No instance here"**. The workflow was reconstructed from
its three consumers:

| Evidence | What it tells us |
|---|---|
| `ApplicationModal.jsx` (historical) | `POST {resume: <parsed résumé JSON>, job_description: <string>}`, called in parallel with the cosine service, from the **browser** |
| `/api/parseResume` prompt | the `resume` input shape: `user.personalDetails`, `socialLinks`, `education[]`, `experience[]`, `projects[]`, `skills[]`, `achievements[]`, `certifications[]` |
| `models/Application.js` | the output, stored verbatim: `cumulative_ranking_score`, `section_scores{experience_projects, skills, education_certifications, achievements, social_validation}`, `grouped_summary`, `key_observations[]` |
| Recruiter pages and `/api/ai/agent` | which fields the UI reads (radar over the 5 sections, summary, observations) |
| README | "specialized agents analyze skills, experience, and projects separately" |

## Reconstructed responsibility
n8n was a **5-section résumé-vs-JD scoring agent**. It received a parsed résumé and a job
description and returned five 0–100 section scores, a cumulative score, a summary and observations.
The section names (achievements, social validation) imply one scoring branch per section,
matching the README's "specialized agents".

Separately, the **cosine service** (`cosine-backend.vercel.app/match`, Flask in `backend/app.py`)
returned `{similarity_score}` from OpenAI `text-embedding-3-small`. It now returns **500**
(no key).

## Defects in the original design (fixed, not reproduced)
1. Scores were computed in the browser and **trusted by the server**, so any candidate could post
   their own `aiAnalysis`.
2. The résumé parser prompt said "infer reasonable placeholders", which invites fabrication.
3. No evidence was kept: scores could not be explained or audited.
4. `resumeText` was sent by the client but never persisted.

## Replacement (version-controlled, `backend/hirex/`)
| Original | Replacement |
|---|---|
| n8n webhook | LangGraph graph `hirex/agents.py`, run server-side by FastAPI as a background task after the application is stored |
| 5 section scores from an LLM | 5 sections kept (same keys) but **computed deterministically from verified per-requirement evidence**; LLM specialists judge evidence, they don't invent numbers |
| browser-side `/api/parseResume` (OpenAI) | `hirex/parsing.py` (pypdf/pdfplumber/python-docx), with excerpt offsets and no inference |
| cosine service (OpenAI) | local `all-MiniLM-L6-v2` (the notebook's model) and Qdrant; requirement coverage shown to recruiters |
| Cloudinary résumé storage | local content-addressed storage served through an authorised Next.js route |

The persisted `aiAnalysis` is a **superset** of the original contract (see `API_CONTRACTS.md`), so
the existing recruiter dashboard keeps working without structural changes.
