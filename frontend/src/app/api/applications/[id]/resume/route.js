import { NextResponse } from "next/server"
import Application from "@/models/Application"
import { accessErrorResponse, requireApplicationAccess } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

// Download the original résumé (company recruiter or the applicant only).
export async function GET(request, { params }) {
  try {
    const { id } = await params
    const { application } = await requireApplicationAccess(id)
    if (!application.resumeDoc) return NextResponse.json({ error: "No résumé on file" }, { status: 404 })
    const res = await aiFetch(`/v1/resumes/${application.resumeDoc}/file`)
    return new Response(res.body, {
      headers: {
        "Content-Type": res.headers.get("content-type") || "application/pdf",
        "Content-Disposition": res.headers.get("content-disposition") || "inline",
        "Cache-Control": "private, no-store",
      },
    })
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}

// The applicant replaces their résumé; it is re-parsed and the analysis re-runs.
export async function POST(request, { params }) {
  try {
    const { id } = await params
    const { application, user } = await requireApplicationAccess(id)
    if (String(application.user) !== String(user.id)) {
      return NextResponse.json({ error: "Only the applicant can replace the résumé" }, { status: 403 })
    }
    const form = await request.formData()
    const file = form.get("resume")
    if (!file || typeof file === "string") return NextResponse.json({ error: "A résumé file is required" }, { status: 400 })
    const fd = new FormData()
    fd.append("file", file, file.name || "resume.pdf")
    fd.append("user_id", String(user.id))
    fd.append("source", "application")
    const resume = await aiFetch("/v1/resumes", { method: "POST", formData: fd, timeoutMs: 60000 })
    await Application.updateOne(
      { _id: id },
      { resumeDoc: resume.id, resume: { filename: file.name, contentType: resume.contentType, resumeDocId: resume.id },
        analysisStatus: "queued", updatedAt: new Date() },
    )
    await aiFetch(`/v1/applications/${id}/analyze`, { method: "POST" })
    return NextResponse.json({ message: "Résumé replaced; analysis re-queued", report: resume.report })
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message, code: err.body?.code }, { status: err.status })
    return accessErrorResponse(err)
  }
}
