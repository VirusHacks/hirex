import { NextResponse } from "next/server"
import { accessErrorResponse, requireUser } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

// Candidate → jobs semantic retrieval (Qdrant), with requirement-level explanations.
export async function GET(request) {
  try {
    const user = await requireUser()
    const topK = Math.min(Number(new URL(request.url).searchParams.get("top_k")) || 6, 20)
    const data = await aiFetch(`/v1/candidates/${user.id}/recommendations?top_k=${topK}`)
    return NextResponse.json(data)
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}
