import { NextResponse } from "next/server"
import { accessErrorResponse, requireApplicationAccess } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

// Recruiter re-runs the analysis (e.g. after a failure, or after the job description changed).
export async function POST(request, { params }) {
  try {
    const { id } = await params
    await requireApplicationAccess(id, { recruiterOnly: true })
    const data = await aiFetch(`/v1/applications/${id}/analyze`, { method: "POST" })
    return NextResponse.json(data, { status: 202 })
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}
