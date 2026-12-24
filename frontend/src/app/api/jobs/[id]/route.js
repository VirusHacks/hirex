import { NextResponse } from "next/server"
import mongoose from "mongoose"
import dbConnect from "@/lib/dbConnect"
import Job from "@/models/Job"
import "@/models/Company"
import { accessErrorResponse, requireJobOwner } from "@/lib/access"
import { deleteJobIndexQuietly, indexJobQuietly } from "@/lib/aiService"

const EDITABLE = [
  "title", "description", "requirements", "responsibilities", "location", "locationType", "employmentType",
  "experienceLevel", "salaryMin", "salaryMax", "salaryCurrency", "salaryPeriod", "skills", "benefits",
  "applicationDeadline", "isActive",
]
const ANALYSED = ["title", "description", "requirements", "responsibilities", "skills", "experienceLevel", "isActive"]

export async function GET(request, { params }) {
  try {
    const { id } = await params
    if (!mongoose.Types.ObjectId.isValid(id)) return NextResponse.json({ message: "Job not found" }, { status: 404 })
    await dbConnect()
    const job = await Job.findById(id).populate("company", "name logo industry").lean()
    if (!job) return NextResponse.json({ message: "Job not found" }, { status: 404 })
    // Expose the extracted requirements (useful context), not internal cache metadata.
    if (job.aiProfile) job.aiProfile = { mode: job.aiProfile.mode, requirements: job.aiProfile.profile?.requirements || [] }
    return NextResponse.json({ job, success: true })
  } catch (error) {
    console.error("Get job error:", error)
    return NextResponse.json({ message: "Internal server error", success: false }, { status: 500 })
  }
}

export async function PUT(request, { params }) {
  try {
    const { id } = await params
    await requireJobOwner(id)
    const updates = await request.json()
    const job = await Job.findById(id)
    let reanalyse = false
    for (const key of EDITABLE) {
      if (updates[key] !== undefined) {
        if (ANALYSED.includes(key) && JSON.stringify(job[key]) !== JSON.stringify(updates[key])) reanalyse = true
        job[key] = updates[key]
      }
    }
    await job.save()
    if (reanalyse) indexJobQuietly(id)
    return NextResponse.json({ message: "Job updated successfully", job, success: true })
  } catch (err) {
    if (err?.name === "ValidationError") return NextResponse.json({ message: err.message, success: false }, { status: 400 })
    return accessErrorResponse(err)
  }
}

export async function DELETE(request, { params }) {
  try {
    const { id } = await params
    await requireJobOwner(id)
    await Job.findByIdAndDelete(id)
    deleteJobIndexQuietly(id)
    return NextResponse.json({ message: "Job deleted successfully", success: true })
  } catch (err) {
    return accessErrorResponse(err)
  }
}
