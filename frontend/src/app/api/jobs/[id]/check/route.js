import { NextResponse } from "next/server"
import mongoose from "mongoose"
import { accessErrorResponse, requireUser } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

// Candidate self-check: run the evidence pipeline on the signed-in user's own profile résumé against this job.
// The user id comes from the session only, so a candidate can only ever check their own résumé.
export async function POST(_request, { params }) {
  try {
    const user = await requireUser()
    const { id } = await params
    if (!mongoose.Types.ObjectId.isValid(id)) return NextResponse.json({ error: "Invalid job id" }, { status: 400 })
    const data = await aiFetch(`/v1/candidates/${user.id}/check`, { method: "POST", json: { job_id: id }, timeoutMs: 120000 })
    return NextResponse.json(data)
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}
