import { NextResponse } from "next/server"
import Application from "@/models/Application"
import "@/models/Job"
import "@/models/Company"
import "@/models/User"
import { accessErrorResponse, requireApplicationAccess } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

const STATUSES = ["pending", "reviewing", "shortlisted", "rejected", "hired"]

export async function GET(request, { params }) {
  try {
    const { id } = await params
    const { isRecruiter } = await requireApplicationAccess(id)
    const application = await Application.findById(id)
      .populate({ path: "job", select: "title company skills experienceLevel", populate: { path: "company", select: "name logo" } })
      .populate("user", "name email")
      .lean()

    // Parsed résumé (sections, excerpts, structured profile) for evidence display.
    let resumeParsed = null
    if (application.resumeDoc) {
      try {
        resumeParsed = await aiFetch(`/v1/resumes/${application.resumeDoc}`)
      } catch (e) {
        resumeParsed = { unavailable: true, error: e.message }
      }
    }
    // Candidates see their own application status, not the recruiter-facing analysis.
    if (!isRecruiter) {
      delete application.aiAnalysis
      delete application.cosine
      delete application.notes
      delete application.statusHistory
    }
    return NextResponse.json({ ...application, resumeParsed, viewer: isRecruiter ? "recruiter" : "applicant" })
  } catch (err) {
    return accessErrorResponse(err)
  }
}

// Status changes are a human decision made by the recruiter who owns the company.
export async function PATCH(request, { params }) {
  try {
    const { id } = await params
    const { user } = await requireApplicationAccess(id, { recruiterOnly: true })
    const data = await request.json()
    if (data.status !== undefined && !STATUSES.includes(data.status)) {
      return NextResponse.json({ error: "Invalid status" }, { status: 400 })
    }
    const update = {}
    if (data.status !== undefined) update.status = data.status
    const ops = { $set: { ...update, updatedAt: new Date() } }
    // Audit trail: every human status change is recorded with who and when.
    const current = await Application.findById(id).select("status").lean()
    if (data.status !== undefined && data.status !== current?.status) {
      ops.$push = { statusHistory: { from: current?.status, to: data.status, by: user.name || user.email, byId: user.id, at: new Date() } }
    }
    if (typeof data.note === "string" && data.note.trim()) {
      ops.$push = { ...(ops.$push || {}), notes: { author: user.name || user.email, authorId: user.id, content: data.note.trim().slice(0, 4000) } }
    }
    const application = await Application.findByIdAndUpdate(id, ops, { new: true })
      .select("-aiAnalysis")
      .lean()
    return NextResponse.json({ message: "Application updated successfully", application })
  } catch (err) {
    return accessErrorResponse(err)
  }
}

// The applicant withdraws: deletes the application, its analysis, its résumé copy and its index entry.
export async function DELETE(request, { params }) {
  try {
    const { id } = await params
    const { application, user } = await requireApplicationAccess(id)
    if (String(application.user) !== String(user.id)) {
      return NextResponse.json({ error: "Only the applicant can withdraw an application" }, { status: 403 })
    }
    try {
      await aiFetch(`/v1/applications/${id}`, { method: "DELETE" })
    } catch (err) {
      if (!(err instanceof AIServiceError && err.status === 404)) throw err
    }
    await Application.deleteOne({ _id: id })
    return NextResponse.json({ message: "Application withdrawn and its data deleted" })
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}
