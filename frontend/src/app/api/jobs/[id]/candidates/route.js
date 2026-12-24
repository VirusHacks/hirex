import { NextResponse } from "next/server"
import { accessErrorResponse, requireJobOwner } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

// Job → candidates semantic retrieval, scoped to the caller's company (or this job only).
export async function GET(request, { params }) {
  try {
    const { id } = await params
    await requireJobOwner(id)
    const sp = new URL(request.url).searchParams
    const scope = sp.get("scope") === "job" ? "job" : "company"
    const topK = Math.min(Number(sp.get("top_k")) || 10, 30)
    const data = await aiFetch(`/v1/jobs/${id}/candidates?scope=${scope}&top_k=${topK}`)
    return NextResponse.json(data)
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}
