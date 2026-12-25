import { NextResponse } from "next/server"
import Application from "@/models/Application"
import { accessErrorResponse, requireCompanyOwner } from "@/lib/access"

// Recruiter-only: applications across one company the caller manages.
export async function GET(request, { params }) {
  try {
    const { id } = await params
    const { company } = await requireCompanyOwner(id)
    const applications = await Application.find({ company: id })
      .select("fullName status job createdAt analysisStatus cosine aiAnalysis.cumulative_ranking_score")
      .sort({ createdAt: -1 })
      .lean()
    return NextResponse.json({ company, applications })
  } catch (err) {
    return accessErrorResponse(err)
  }
}
