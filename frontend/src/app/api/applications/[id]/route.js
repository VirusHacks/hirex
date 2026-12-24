import { NextResponse } from "next/server"
import Application from "@/models/Application"
import "@/models/Job"
import "@/models/Company"
import "@/models/User"
import { accessErrorResponse, requireApplicationAccess } from "@/lib/access"
import { aiFetch } from "@/lib/aiService"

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
    if (typeof data.note === "string" && data.note.trim()) {
      ops.$push = { notes: { author: user.name || user.email, authorId: user.id, content: data.note.trim().slice(0, 4000) } }
    }
    const application = await Application.findByIdAndUpdate(id, ops, { new: true })
      .select("-aiAnalysis")
      .lean()
    return NextResponse.json({ message: "Application updated successfully", application })
  } catch (err) {
    return accessErrorResponse(err)
  }
}
