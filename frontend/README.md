# HireX web app

The Next.js 15 frontend for HireX: candidate and recruiter pages, NextAuth sign-in, tenant checks, and the API routes
that call the HireX AI service.

```bash
cp .env.example .env.local      # MONGODB_URI, NEXTAUTH_SECRET, AI_SERVICE_URL, HIREX_SERVICE_TOKEN
npm ci --legacy-peer-deps
npm run dev                     # http://localhost:3000
npx playwright test             # E2E against the running stack
```

Product overview, architecture and measurements: the [repository README](../README.md). Working on the code with an
AI assistant: [`AGENTS.md`](../AGENTS.md).
