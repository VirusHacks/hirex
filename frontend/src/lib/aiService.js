// Server-only client for the HireX AI service (backend/). The browser never calls it directly.
import "server-only"

const BASE = process.env.AI_SERVICE_URL || "http://localhost:8000"

export class AIServiceError extends Error {
  constructor(message, status = 502, body = null) {
    super(message)
    this.status = status
    this.body = body
  }
}

export async function aiFetch(path, { method = "GET", json, formData, timeoutMs = 30000 } = {}) {
  const headers = { "X-Service-Token": process.env.HIREX_SERVICE_TOKEN || "" }
  let body
  if (json !== undefined) {
    headers["Content-Type"] = "application/json"
    body = JSON.stringify(json)
  } else if (formData) {
    body = formData
  }
  let res
  try {
    res = await fetch(`${BASE}${path}`, { method, headers, body, signal: AbortSignal.timeout(timeoutMs), cache: "no-store" })
  } catch (err) {
    const timedOut = err?.name === "TimeoutError"
    throw new AIServiceError(
      timedOut ? "The AI service timed out." : "The AI service is unreachable. Is it running on " + BASE + "?",
      timedOut ? 504 : 503,
    )
  }
  if (path.endsWith("/file")) {
    if (!res.ok) throw new AIServiceError("Résumé file unavailable", res.status)
    return res
  }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new AIServiceError(data.error || `AI service error (${res.status})`, res.status, data)
  return data
}

// Fire-and-forget helpers for indexing; failures are logged, never block the user action.
export async function indexJobQuietly(jobId) {
  try {
    await aiFetch(`/v1/jobs/${jobId}/index`, { method: "POST", timeoutMs: 60000 })
  } catch (e) {
    console.warn(`[ai] job ${jobId} not indexed: ${e.message}`)
  }
}

export async function deleteJobIndexQuietly(jobId) {
  try {
    await aiFetch(`/v1/jobs/${jobId}`, { method: "DELETE" })
  } catch (e) {
    console.warn(`[ai] job ${jobId} not removed from index: ${e.message}`)
  }
}

export function aiErrorResponse(err) {
  const status = err instanceof AIServiceError ? err.status : 500
  return Response.json({ error: err.message || "AI service error", code: err.body?.code }, { status })
}
