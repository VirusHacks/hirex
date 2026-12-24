# HireX — Architecture as found (before restoration)

## Existing architecture and broken dependencies

```mermaid
flowchart LR
  subgraph Browser
    UI[Next.js pages<br/>candidate + recruiter]
    MOD[ApplicationModal<br/>pdf.js text extraction]
  end
  subgraph Next["Next.js 15 server (Vercel)"]
    API[/API routes/]
    PR[/api/parseResume<br/>gpt-4o-mini/]
    AG[/api/ai/agent<br/>gpt-4o, no auth/]
  end
  DB[(MongoDB Atlas<br/>placeholder URI)]
  N8N{{n8n Cloud webhook<br/>404 — instance gone}}
  COS{{cosine-backend.vercel.app<br/>Flask + OpenAI embeddings<br/>500}}
  CLD{{Cloudinary<br/>no credentials}}
  OAI{{OpenAI<br/>no key}}

  UI --> API --> DB
  MOD -->|extracted text| PR --> OAI
  MOD -->|resume JSON + JD| N8N
  MOD -->|JD + resume text| COS --> OAI
  MOD -->|aiAnalysis + cosine computed in browser| API
  API -->|resume file| CLD
  UI --> AG --> OAI
  AG --> DB

  classDef dead fill:#fde2e2,stroke:#c0392b,color:#000;
  class N8N,COS,CLD,OAI dead;
```

## Application data flow (as found)

```mermaid
sequenceDiagram
  participant C as Candidate browser
  participant N as Next API
  participant W as n8n (dead)
  participant S as cosine-backend (dead)
  participant M as MongoDB
  C->>C: pdf.js extracts text
  C->>N: POST /api/parseResume (OpenAI)
  par browser-side analysis
    C->>W: {resume, job_description}
    W-->>C: {output:{cumulative_ranking_score, section_scores, grouped_summary, key_observations}}
  and
    C->>S: {job_description, resume_text}
    S-->>C: {similarity_score}
  end
  C->>N: POST /api/jobs/:id/applications (multipart, aiAnalysis + cosine from client)
  N->>M: save application (scores trusted as sent)
```

## Missing n8n dependency

The only n8n call is the analysis webhook. Its contract is reconstructed from three
consumers: `ApplicationModal.jsx` (request), `models/Application.js` (persisted shape) and
the recruiter pages and `/api/ai/agent` (fields read). See `MISSING_BACKEND_ANALYSIS.md`.

## AI pipeline (as found)

```mermaid
flowchart LR
  A[Resume text] --> B[remove_bias: pronoun replace] --> C[OpenAI text-embedding-3-small]
  D[Job description] --> B2[remove_bias] --> C2[OpenAI embedding]
  C & C2 --> E[cosine similarity, one pair]
  F[Notebook only: BART summarise → MiniLM → Qdrant top-K] -.never deployed.-> E
```

## Database interactions

Mongoose models: `User` (role user|employer), `Company` (userId owner), `Job` (company ref),
`Application` (job, user, company, résumé {url}, aiAnalysis, cosine, status). There are no
indexes beyond Company (userId, name) and no uniqueness on (job, user).
