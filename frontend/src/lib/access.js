// Authorisation helpers: every recruiter-side route must prove the caller owns the company.
import "server-only"
import mongoose from "mongoose"
import { getServerSession } from "next-auth/next"
import { authOptions } from "@/app/api/auth/[...nextauth]/route"
import dbConnect from "@/lib/dbConnect"
import Company from "@/models/Company"
import Job from "@/models/Job"
import Application from "@/models/Application"

export class AccessError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export async function requireUser() {
  const session = await getServerSession(authOptions)
  if (!session?.user?.id) throw new AccessError("Not signed in", 401)
  await dbConnect()
  return session.user
}

function assertId(id, what) {
  if (!mongoose.Types.ObjectId.isValid(id)) throw new AccessError(`Invalid ${what} id`, 400)
}

export async function requireCompanyOwner(companyId) {
  const user = await requireUser()
  assertId(companyId, "company")
  const company = await Company.findById(companyId).lean()
  if (!company) throw new AccessError("Company not found", 404)
  if (String(company.userId) !== String(user.id)) throw new AccessError("You do not manage this company", 403)
  return { user, company }
}

export async function requireJobOwner(jobId) {
  const user = await requireUser()
  assertId(jobId, "job")
  const job = await Job.findById(jobId).lean()
  if (!job) throw new AccessError("Job not found", 404)
  const company = await Company.findById(job.company).lean()
  if (!company || String(company.userId) !== String(user.id)) throw new AccessError("You do not manage this job", 403)
  return { user, job, company }
}

// Recruiter who owns the company, or the candidate who submitted the application.
export async function requireApplicationAccess(applicationId, { recruiterOnly = false } = {}) {
  const user = await requireUser()
  assertId(applicationId, "application")
  const application = await Application.findById(applicationId).lean()
  if (!application) throw new AccessError("Application not found", 404)
  const company = await Company.findById(application.company).lean()
  const isRecruiter = company && String(company.userId) === String(user.id)
  const isApplicant = String(application.user) === String(user.id)
  if (!isRecruiter && (recruiterOnly || !isApplicant)) throw new AccessError("Not allowed", 403)
  return { user, application, company, isRecruiter, isApplicant }
}

export function accessErrorResponse(err) {
  if (err instanceof AccessError) return Response.json({ error: err.message }, { status: err.status })
  console.error(err)
  return Response.json({ error: "Internal server error" }, { status: 500 })
}
