# Deploying HireX

The live demo runs on free or near-free tiers, all in AWS `us-east-1` so every hop stays in one region:

| Piece | Service | Notes |
| --- | --- | --- |
| Web app (Next.js) | Vercel, project `hirex`, region `iad1` | [`frontend/vercel.json`](../frontend/vercel.json) |
| AI service (FastAPI) | AWS Lambda `hirex-ai`, container image in ECR `hirex-ai`, arm64, 3 GB | [`backend/Dockerfile.lambda`](../backend/Dockerfile.lambda) · [`backend/lambda_handler.py`](../backend/lambda_handler.py) |
| Database **and** vectors | MongoDB Atlas M0 (free), project `hirex`, `US_EAST_1` | `VECTOR_STORE=atlas`: Atlas Vector Search replaces Qdrant |
| Analysis queue | Asynchronous Lambda self-invocation | Replaces Kafka in this deployment (at-least-once, 2 retries) |

```mermaid
flowchart LR
  U[Browser] --> V[Vercel · Next.js<br/>NextAuth · tenant checks]
  V -- X-Service-Token --> L[Lambda Function URL<br/>FastAPI via Mangum]
  L -- InvocationType=Event --> L2[Lambda · analysis<br/>LangGraph pipeline]
  V --> M[(Atlas M0<br/>app data)]
  L --> M
  L2 --> M
  L & L2 --> AV[(Atlas Vector Search<br/>vec_hirex_jobs · vec_hirex_applications)]
  L2 --> G[Gemini → Groq → OpenRouter]
```

## How the Lambda build differs from local

- **Entry point.** `lambda_handler.handler` serves HTTP events through Mangum and runs `{"hirex_task": "analyze"}`
  events with the same handler as the Kafka worker (including the already-analysed check). Setup (embedding model,
  indexes) runs once per container on the first event, not at import, so slow cold starts don't hit Lambda's
  10-second init limit.
- **Analyses.** On Lambda, nothing may run after the response, so `POST /v1/applications/{id}/analyze` invokes the
  same function asynchronously and returns `202`. Lambda queues the event and retries a failure twice. If the
  dispatch itself fails, the analysis runs inside the request instead of being dropped.
- **Vectors.** `VECTOR_STORE=atlas` keeps one document per point in `vec_hirex_jobs` / `vec_hirex_applications` with
  a `vectorSearch` index named `vector_index` (384-d cosine, filter fields `company_id`, `job_id`, `user_id`,
  `is_active`). Scores are converted back to raw cosine, so similarities match the Qdrant store. Local development
  keeps Qdrant (local MongoDB has no `$vectorSearch`).
- **Timeouts.** `MONGO_TIMEOUT_MS=15000` gives Atlas replica-set discovery time from a cold container.

## Environment

AI service (Lambda environment): `MONGODB_URI`, `VECTOR_STORE=atlas`, `MONGO_TIMEOUT_MS=15000`,
`HIREX_SERVICE_TOKEN`, the model keys (`GEMINI_API_KEYS`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, …) and
`LLM_PROVIDERS`. Lambda sets `AWS_LAMBDA_FUNCTION_NAME` itself, which switches on the self-invocation dispatch.

Web app (Vercel, production): `MONGODB_URI`, `NEXTAUTH_SECRET`, `NEXTAUTH_URL`, `AI_SERVICE_URL` (the Function URL)
and `HIREX_SERVICE_TOKEN`.

Secrets live only in the services' own settings and in a local, git-ignored `backend/.env.deploy`.

## Commands

```bash
# Atlas: free M0 + database user + network access (Lambda and Vercel have dynamic IPs)
atlas projects create hirex
atlas clusters create hirex --projectId <project> --provider AWS --region US_EAST_1 --tier M0
atlas dbusers create readWriteAnyDatabase --username hirex-app --password <generated> --projectId <project>
atlas accessLists create 0.0.0.0/0 --type cidrBlock --projectId <project>

# AI service image → ECR → Lambda
cd backend
docker build --platform linux/arm64 --provenance=false -f Dockerfile.lambda -t hirex-ai-lambda .
docker tag hirex-ai-lambda <account>.dkr.ecr.us-east-1.amazonaws.com/hirex-ai:latest
docker push <account>.dkr.ecr.us-east-1.amazonaws.com/hirex-ai:latest
aws lambda update-function-code --function-name hirex-ai --image-uri <account>.dkr.ecr.us-east-1.amazonaws.com/hirex-ai:latest

# The Lambda role needs AWSLambdaBasicExecutionRole plus lambda:InvokeFunction on its own ARN (self-invocation).
# Function URL: auth type NONE; the service checks X-Service-Token on every /v1 route.

# Seed the demo data into Atlas (fresh database; never --reset a shared one)
VECTOR_STORE=atlas MONGODB_URI=<atlas uri> .venv/bin/python -m demo.seed --force

# Web app
cd ../frontend && vercel link --project hirex && vercel deploy --prod
```

## Costs

Atlas M0 is free. Lambda's always-free allowance (1M requests and 400,000 GB-seconds a month) covers demo traffic.
ECR stores one image of about 0.7 GB (roughly $0.07 a month; a lifecycle rule keeps only the last 3 images). Vercel
Hobby is free.

## Known limits of the demo deployment

- The first request after Lambda has been idle is a cold start (about 15–60 s while the image and the embedding model
  load); warm requests take about a second.
- Atlas M0 is a shared 512 MB cluster: fine for the fictional demo data, not for production volume.
- No Kafka in this deployment: the Lambda dispatch gives the same at-least-once behaviour, without the worker
  group's throughput numbers, which were measured locally (see the README).
