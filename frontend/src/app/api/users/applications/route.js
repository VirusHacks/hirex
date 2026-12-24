import { NextResponse } from "next/server"
import Application from "@/models/Application"
import "@/models/Job"
import "@/models/Company"
import { accessErrorResponse, requireUser } from "@/lib/access"

// Candidate's own application history. Recruiter-facing analysis is not exposed here.
export async function GET() {
  try {
    const user = await requireUser()
    const applications = await Application.find({ user: user.id })
      .select("job company status createdAt resume.filename analysisStatus")
      .populate({ path: "job", select: "title location locationType employmentType company", populate: { path: "company", select: "name logo" } })
      .sort({ createdAt: -1 })
      .lean()
    return NextResponse.json({ applications })
  } catch (err) {
    return accessErrorResponse(err)
  }
}
