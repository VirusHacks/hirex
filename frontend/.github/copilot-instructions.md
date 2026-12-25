# AI agent instructions for this repo

1. **Architecture overview**  
   - Next.js 15 App Router app under `src/app` with file-based routes for pages (`page.jsx`), dashboards (`/dashboard`, `/admin`), and APIs under `src/app/api/*` using the `route.js` convention.  
   - MongoDB + Mongoose models live in `src/models` (`User.js`, `Company.js`, `Job.js`, `Application.js`) and are wired via `src/lib/dbConnect.js`. Always call `dbConnect()` at the top of any new server route before using models.  
   - Authentication is handled by NextAuth in `src/app/api/auth/[...nextauth]/route.js`, combined with a custom `src/middleware.js` and helpers in `src/lib/auth.js` for role-based access and propagating `x-user-id` / `x-user-role` headers into API handlers.  
   - AI features live mainly under `src/app/api/ai/**` and `src/lib/prompt*.js`, plus `src/lib/parseResume.js` for resume text extraction.

2. **Server/API patterns**  
   - API routes use `export async function GET/POST` from `next/server` and usually follow the pattern: `await dbConnect() → auth/session check (if needed) → business logic → `NextResponse.json(...)`. See `src/app/api/jobs/route.js` and `src/app/api/applications/route.js` for canonical examples.  
   - For authenticated routes, prefer `getServerSession(authOptions)` (from `next-auth/next`) or `getUserIdFromRequest()` / `verifyRole()` from `src/lib/auth.js` instead of re-parsing JWTs.  
   - When adding new protected endpoints under `/api/jobs`, `/api/applications`, `/api/companies`, or `/api/users/profile`, update `src/middleware.js` only if you introduce a *new* top-level path that should be guarded.

3. **Data model conventions**  
   - `User.role` is either `"user"` or `"employer"`; middleware and dashboards assume these exact strings. Do not introduce new roles without also updating `middleware.js` and any admin/role checks.  
   - `Job` documents require a `company` (ref `Company`) and `employer` (ref `User`). Follow the mapping logic in `POST` of `src/app/api/jobs/route.js` when creating jobs from new flows.  
   - `Application` documents always link `job`, `user`, and `company`, and may store `resume` metadata and `aiAnalysis` fields. When creating applications, mirror the logic in `POST` of `src/app/api/applications/[id]/route.js` (and keep the uniqueness check `findOne({ job, user })`).

4. **AI / external services**  
   - OpenAI: `src/app/api/parseResume/route.js` calls OpenAI via the `openai` SDK and expects a *JSON object* response shaped by the `systemMessage`. If you change the JSON schema there, also adjust any frontend code that consumes the structured resume.  
   - Gemini + LangChain: `src/app/api/ai/jobs/[id]/pathway/route.js` uses `ChatGoogleGenerativeAI` with `careerPathwayTemplate` from `src/lib/prompt.templates.js`. Preserve the prompt variables (`title`, `description`, `requirements`) and the `parseToJson` post-processing when extending this pipeline.  
   - SerpAPI: the same pathway route enriches AI output with live certification links via `getJson` from `serpapi`. Any new SerpAPI usage should follow that pattern and read `process.env.SERP_API_KEY`.  
   - Cloudinary: there are two helpers—`src/lib/cloudinary.js` (server-side upload streams, used in application APIs) and `src/lib/uploadUtils.js` (file → base64 uploads, more browser-oriented). Reuse these instead of calling the Cloudinary SDK directly.

5. **Auth & routing rules**  
   - NextAuth session shape (id, role, phoneNumber, profile) is set in `jwt` and `session` callbacks in `src/app/api/auth/[...nextauth]/route.js`. Any changes to user fields here must be reflected wherever `session.user.*` is read (e.g., layouts, dashboards, middleware).  
   - `src/middleware.js` distinguishes page routes vs API routes and redirects users based on `token.role` to `/admin` (employer) or `/dashboard` (user). When adding new top-level pages, ensure they either count as public (`/signin`, `/signup`, `/`) or are covered by existing matcher rules.  
   - For role- or auth-dependent UI, prefer server components using `getServerSession` (see `src/app/layout.jsx`) or client components wrapped in `SessionProvider` from `src/components/session-provider.js`.

6. **Developer workflows**  
   - Local dev: run `npm run dev` and open `http://localhost:3000`. Main marketing/landing page is `src/app/page.jsx`; dashboards live in `src/app/dashboard` and `src/app/admin`.  
   - Linting: `npm run lint` uses the Next.js/ESLint setup from `eslint.config.mjs`. Match existing import aliases (`@/lib`, `@/models`, `@/components`) when adding files.  
   - Seeding: the Node script lives at `src/scripts/seed.js` and is also exposed via the server action `src/app/actions/seedDatabase.js`. The `"seed"` npm script in `package.json` currently points at `scripts/seed.js` (root-relative) and may be outdated—if you need to run seeding from Node, call `node src/scripts/seed.js` or update the script accordingly.

7. **Gotchas / legacy code**  
   - `src/scripts/seed.js` was written against older schema field names (`student/recruiter`, `jobType`, `salary` etc.) and does not fully match the current `User`, `Company`, `Job`, and `Application` models. If you modify models, either update this seeder or avoid relying on it.  
   - Some utilities (for example resume parsing in `src/lib/parseResume.js`) use dynamic imports and build-phase guards; replicate those patterns when introducing heavy server-only dependencies (PDF/Doc parsers, AI SDKs) to avoid Next.js build errors.

8. **How to extend safely**  
   - When adding new API routes, follow the existing folder structure under `src/app/api` and copy an existing route file as a starting point, reusing `dbConnect`, NextAuth session checks, and consistent JSON response shapes (`{ success, message, ... }`).  
   - When adding new AI-powered features, centralize prompts in `src/lib/prompt.js` / `src/lib/prompt.templates.js` and keep responses either strictly JSON (using model-level `response_format`) or clearly documented for the frontend.
