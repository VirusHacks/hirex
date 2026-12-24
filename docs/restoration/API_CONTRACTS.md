# API contracts

## Browser → Next.js (authorisation enforced here)

| Method & path | Who | Purpose |
|---|---|---|
| `POST /api/jobs/:id/applications` (multipart `resume`, `applicationData`) | signed-in candidate | parse résumé, store application, queue analysis. 201 / 409 duplicate / 413 / 415 / 422 unparseable |
| `GET /api/jobs/:id/applications` | recruiter owning the job | applications with `aiAnalysis` (trace omitted) |
| `GET /api/applications/:id` | owning recruiter or the applicant | application + `resumeParsed`. Applicants never receive `aiAnalysis`/`notes` |
| `PATCH /api/applications/:id` `{status?, note?}` | owning recruiter | human status change; append a note |
| `POST /api/applications/:id/analyze` | owning recruiter | re-run analysis (202) |
| `GET /api/applications/:id/resume` | owning recruiter or applicant | original file stream |
| `POST /api/applications/:id/resume` | the applicant | replace résumé, re-parse, re-analyse |
| `GET /api/jobs/:id/candidates?scope=company\|job` | owning recruiter | job → candidates retrieval |
| `GET /api/recommendations?top_k=` | signed-in candidate | candidate → jobs retrieval |
| `GET/POST /api/users/resume` | signed-in user | profile résumé |
| `POST /api/ai/agent` `{jobId, applicationId?, compareApplicationId?, messages}` | owning recruiter | grounded assistant |
| `GET /api/companies/:id/applications` | owning recruiter | company-wide list (light fields) |

Errors are `{error}` with 400/401/403/404/409/413/415/422/503/504.

## Next.js → AI service (`X-Service-Token`, `AI_SERVICE_URL`)

| Method & path | Response |
|---|---|
| `GET /health` | `{status, mongo, qdrant, embedding_model, llm:{configured, models, stats}, pipeline_version}` |
| `POST /v1/resumes` (multipart `file`, `user_id`, `source`) | `{id, filename, pages, report{confidence, sections_found, sections_missing, warnings, injection_flags, chunk_count}, sections, links, chunks[{id, section, text}], profile}` or `422 {error, code}` with code ∈ `empty_file, too_large, unsupported_type, invalid_pdf, encrypted_pdf, invalid_docx, no_text` |
| `GET /v1/resumes/:id`, `GET /v1/resumes/:id/file` | parsed résumé / original bytes |
| `POST /v1/jobs/:id/index`, `DELETE /v1/jobs/:id` | analyse requirements (cached by content hash) and upsert/delete the job vector |
| `POST /v1/applications/:id/analyze` (202), `/analyze/sync` | run the graph; writes to Mongo |
| `GET /v1/jobs/:id/candidates?scope&top_k` | `{results[{applicationId, name, appliedFor, similarity, requirementCoverage, topMatches[]}], note}` |
| `GET /v1/candidates/:userId/recommendations?top_k` | `{results[{jobId, title, company, similarity, requirementCoverage, topMatches[], weakest[]}]}` |
| `POST /v1/assistant/chat` `{job_id, application_ids[], messages[]}` | `{content, citations[], unverified_citations[], insufficient_information, candidates[{tag, applicationId, name}], available}` |
| `POST /v1/admin/reindex` | rebuild both vector indexes |
| `GET /v1/fairness/report` | latest AIF360 audit JSON |

## Persisted `Application.aiAnalysis` (superset of the original n8n output)

```jsonc
{
  // original contract, unchanged keys
  "cumulative_ranking_score": 85.8,
  "section_scores": {"experience_projects": 80, "skills": 89.3, "education_certifications": null,
                     "achievements": 100, "social_validation": 70},
  "grouped_summary": "…", "key_observations": ["…"],
  // evidence extensions
  "requirements": [{"id": "R2", "text": "…", "kind": "experience", "importance": "required",
                    "status": "demonstrated|related|listed_only|not_found", "quote": "…", "rationale": "…",
                    "evidence": [{"id": "E5", "section": "experience", "text": "…"}], "best_similarity": 0.48}],
  "strengths": [{"text": "…", "evidence_ids": ["E5"]}], "clarifications": [...], "interview_questions": [...],
  "relevant_projects": [...], "achievements": [...], "links": {"github": "…", "verified": false},
  "evidence_counts": {...}, "method": {"credit_per_status": {...}, "cumulative_weights": {...}, "notes": [...]},
  "quality": {"schema_valid": true, "numeric_valid": true, "flags": [], "corrections": [], "retries": 0,
              "reliability": {"level": "high|medium|low", "reasons": ["…"]}},
  "modes": {"job_analysis": "llm", "skills": "llm", "synthesis": "llm", ...},
  "trace": [{"node": "assess_skills", "ms": 8559, "mode": "llm"}],
  "requirement_coverage": 0.5056, "semantic_similarity": 0.7321, "coverage_matches": [...],
  "pipeline_version": "hirex-analysis/2.0", "duration_ms": 41900, "generated_at": "…"
}
```

`Application.cosine` holds `requirement_coverage` (cosine-based, robust to unrelated content; see
`FAIRNESS_EVALUATION.md`). `education_certifications` is `null` when the job states no education
requirement. Other new fields: `resumeDoc`, `analysisStatus` (queued, processing, complete or
failed), `analysisError`, `notes[]`, and a unique index on (job, user).
