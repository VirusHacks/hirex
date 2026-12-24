import { NextResponse } from "next/server"
import User from "@/models/User"
import { accessErrorResponse, requireUser } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

// Candidate profile résumé: GET the parsed version, POST a new file (parsed by the AI service).
export async function GET() {
  try {
    const user = await requireUser()
    const u = await User.findById(user.id).lean()
    const id = u?.profile?.resumeDocId
    if (!id) return NextResponse.json({ resume: null })
    return NextResponse.json({ resume: await aiFetch(`/v1/resumes/${id}`) })
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}

export async function POST(request) {
  try {
    const user = await requireUser()
    const form = await request.formData()
    const file = form.get("resume")
    if (!file || typeof file === "string") return NextResponse.json({ error: "A résumé file is required" }, { status: 400 })
    if (file.size > 5 * 1024 * 1024) return NextResponse.json({ error: "Résumé must be smaller than 5 MB" }, { status: 413 })
    const fd = new FormData()
    fd.append("file", file, file.name || "resume.pdf")
    fd.append("user_id", String(user.id))
    fd.append("source", "profile")
    const resume = await aiFetch("/v1/resumes", { method: "POST", formData: fd, timeoutMs: 60000 })
    await User.updateOne({ _id: user.id }, { $set: { "profile.resumeDocId": resume.id, "profile.resumeOriginalName": file.name } })
    return NextResponse.json({ resume }, { status: 201 })
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message, code: err.body?.code }, { status: err.status })
    return accessErrorResponse(err)
  }
}
