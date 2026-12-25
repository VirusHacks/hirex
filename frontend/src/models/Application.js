import mongoose from "mongoose"

const applicationSchema = new mongoose.Schema(
  {
    job: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Job",
      required: true,
    },
    user: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "User",
      required: true,
    },
    company: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "Company",
      required: true,
    },
    fullName: {
      type: String,
      required: true,
    },
    email: {
      type: String,
      required: true,
    },
    phone: {
      type: String,
      required: true,
    },
    resume: {
      url: String,
      publicId: String,
      filename: String,
      contentType: String,
      resumeDocId: String,
    },
    coverLetter: String,
    portfolioUrl: String,
    linkedinUrl: String,
    githubUrl: String,
    referral: String,
    status: {
      type: String,
      enum: ["pending", "reviewing", "shortlisted", "rejected", "hired"],
      default: "pending",
    },
    questions: {
      type: Map,
      of: String,
      default: {},
    },
    // Résumé processed by the HireX AI service (backend/): text, sections, evidence excerpts.
    resumeDoc: { type: mongoose.Schema.Types.ObjectId },
    // AI analysis written ONLY by the AI service (never accepted from the browser).
    // Summary fields read by the dashboard (cumulative_ranking_score, section_scores, grouped_summary,
    // key_observations) and adds evidence: requirements, quotes, quality, trace.
    aiAnalysis: { type: mongoose.Schema.Types.Mixed },
    analysisStatus: {
      type: String,
      enum: ["queued", "processing", "complete", "failed"],
      default: "queued",
    },
    analysisError: String,
    // Audit trail of human status decisions.
    statusHistory: [
      {
        from: String,
        to: String,
        by: String,
        byId: { type: mongoose.Schema.Types.ObjectId, ref: "User" },
        at: { type: Date, default: Date.now },
      },
    ],
    // Recruiter notes (human-authored, visible only to the company's recruiters).
    notes: [
      {
        author: String,
        authorId: { type: mongoose.Schema.Types.ObjectId, ref: "User" },
        content: { type: String, maxlength: 4000 },
        createdAt: { type: Date, default: Date.now },
      },
    ],
    // Cosine similarity between job and résumé embeddings (retrieval signal, not a hiring score).
    cosine: {
      type: Number,
    },
    createdAt: {
      type: Date,
      default: Date.now,
    },
    updatedAt: {
      type: Date,
      default: Date.now,
    },
  },
  {
    timestamps: true,
  },
)

// One application per candidate per job (duplicate-submission protection).
applicationSchema.index({ job: 1, user: 1 }, { unique: true })



const Application = mongoose.models.Application || mongoose.model("Application", applicationSchema)

export default Application

