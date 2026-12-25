import { NextResponse } from "next/server"
import mongoose from "mongoose"
import Application from "@/models/Application"
import Job from "@/models/Job"
import User from "@/models/User"
import "@/models/Company"
import { AccessError, accessErrorResponse, requireJobOwner, requireUser } from "@/lib/access"
import { AIServiceError, aiFetch } from "@/lib/aiService"

const MAX_BYTES = 5 * 1024 * 1024
const ALLOWED = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]

// Recruiter view: all applications for a job the caller manages.
export async function GET(request, { params }) {
  try {
    const { id } = await params
    const { job } = await requireJobOwner(id)
    const applications = await Application.find({ job: id })
      .select("-aiAnalysis.trace")
      .sort({ createdAt: -1 })
      .lean()
    return NextResponse.json({ job, applications })
  } catch (err) {
    return accessErrorResponse(err)
  }
}

// Candidate submits an application. The résumé is parsed and analysed server-side by the
// AI service; nothing score-like is accepted from the browser.
export async function POST(request, { params }) {
  try {
    const { id } = await params
    const user = await requireUser()
    if (!mongoose.Types.ObjectId.isValid(id)) throw new AccessError("Invalid job id", 400)

    const job = await Job.findById(id).lean()
    if (!job || job.isActive === false) return NextResponse.json({ error: "This job is not accepting applications" }, { status: 404 })
    const dbUser = await User.findById(user.id).lean()
    if (!dbUser) return NextResponse.json({ error: "User not found" }, { status: 404 })
    if (await Application.exists({ job: id, user: user.id })) {
      return NextResponse.json({ error: "You have already applied for this job" }, { status: 409 })
    }

    const formData = await request.formData()
    let fields
    try {
      fields = JSON.parse(formData.get("applicationData") || "{}")
    } catch {
      return NextResponse.json({ error: "Malformed application data" }, { status: 400 })
    }
    const fullName = String(fields.fullName || "").trim().slice(0, 120)
    const email = String(fields.email || "").trim().slice(0, 200)
    const phone = String(fields.phone || "").trim().slice(0, 30)
    if (!fullName || !/\S+@\S+\.\S+/.test(email) || !phone) {
      return NextResponse.json({ error: "Name, a valid email and phone are required" }, { status: 400 })
    }

    const file = formData.get("resume")
    if (!file || typeof file === "string") return NextResponse.json({ error: "A résumé file is required" }, { status: 400 })
    if (file.size > MAX_BYTES) return NextResponse.json({ error: "Résumé must be smaller than 5 MB" }, { status: 413 })
    if (file.type && !ALLOWED.includes(file.type)) {
      return NextResponse.json({ error: "Please upload a PDF or DOCX résumé" }, { status: 415 })
    }

    // 1) Parse + store the résumé (validates content: empty, scanned, corrupt files are rejected here).
    const fd = new FormData()
    fd.append("file", file, file.name || "resume.pdf")
    fd.append("user_id", String(user.id))
    fd.append("source", "application")
    let resume
    try {
      resume = await aiFetch("/v1/resumes", { method: "POST", formData: fd, timeoutMs: 60000 })
    } catch (err) {
      if (err instanceof AIServiceError && err.status === 422) {
        return NextResponse.json({ error: err.message, code: err.body?.code }, { status: 422 })
      }
      throw err
    }

    // 2) Persist the application (unique index on job+user guards against double submits).
    let application
    try {
      application = await Application.create({
        job: job._id,
        user: user.id,
        company: job.company,
        fullName,
        email,
        phone,
        linkedinUrl: resume.links?.linkedin ? `https://${resume.links.linkedin.replace(/^https?:\/\//, "")}` : undefined,
        githubUrl: resume.links?.github ? `https://${resume.links.github.replace(/^https?:\/\//, "")}` : undefined,
        resume: { filename: file.name, contentType: resume.contentType, resumeDocId: resume.id },
        resumeDoc: resume.id,
        status: "pending",
        analysisStatus: "queued",
      })
    } catch (err) {
      if (err?.code === 11000) return NextResponse.json({ error: "You have already applied for this job" }, { status: 409 })
      throw err
    }

    // 3) Queue the agentic analysis (runs in the AI service background; the recruiter UI polls status).
    let analysisQueued = true
    try {
      await aiFetch(`/v1/applications/${application._id}/analyze`, { method: "POST" })
    } catch (err) {
      analysisQueued = false
      await Application.updateOne({ _id: application._id }, { analysisStatus: "failed", analysisError: err.message })
    }

    return NextResponse.json(
      {
        message: "Application submitted successfully",
        application: { _id: application._id, status: application.status },
        resume: { report: resume.report },
        analysisQueued,
      },
      { status: 201 },
    )
  } catch (err) {
    if (err instanceof AIServiceError) return NextResponse.json({ error: err.message }, { status: err.status })
    return accessErrorResponse(err)
  }
}
