import { NextResponse } from "next/server"
import mongoose from "mongoose"
import { accessErrorResponse, requireJobOwner } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

// Recruiter assistant. Authorisation: the caller must manage the job; the AI service then only
// loads applications that belong to that job (no cross-company leakage).
export async function POST(req) {
  try {
    const { messages, jobId, applicationId, compareApplicationId } = await req.json()
    if (!Array.isArray(messages) || !messages.length || messages[messages.length - 1]?.role !== "user") {
      return NextResponse.json({ error: "A user message is required" }, { status: 400 })
    }
    if (!jobId) return NextResponse.json({ error: "jobId is required" }, { status: 400 })
    await requireJobOwner(jobId)
    const application_ids = [applicationId, compareApplicationId].filter((x) => x && mongoose.Types.ObjectId.isValid(x))
    const data = await aiFetch("/v1/assistant/chat", {
      method: "POST",
      json: {
        job_id: jobId,
        application_ids,
        messages: messages.slice(-8).map((m) => ({ role: m.role, content: String(m.content || "").slice(0, 2000) })),
      },
      timeoutMs: 90000,
    })
    return NextResponse.json(data)
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}
