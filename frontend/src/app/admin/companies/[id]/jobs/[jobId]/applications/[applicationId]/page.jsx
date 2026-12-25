"use client"

import { useState, useEffect, useCallback } from "react"
import { useParams, useRouter } from "next/navigation"
import axios from "axios"
import {
  ArrowLeft, Calendar, Mail, Phone, FileText, User, CheckCircle, XCircle, AlertCircle, BarChart3, Award, Clock,
  Briefcase, GraduationCap, Trophy, Users, Star, Download, ExternalLink, MessageSquare, Loader2, RefreshCw, Bot,
  ShieldCheck, HelpCircle, Quote, GitBranch,
} from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Separator } from "@/components/ui/separator"
import { Textarea } from "@/components/ui/textarea"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { AIExplainabilityAgent } from "@/components/agent"
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis,
  YAxis, CartesianGrid, Cell,
} from "recharts"
import { cn } from "@/lib/utils"

const STATUS_OPTIONS = ["pending", "reviewing", "shortlisted", "rejected", "hired"]

// Evidence tiers produced by the analysis pipeline (see docs/restoration/FINAL_ARCHITECTURE.md).
const EVIDENCE = {
  demonstrated: { label: "Demonstrated", className: "bg-green-500/10 text-green-700 border-green-200", fill: "hsl(150, 60%, 45%)" },
  related: { label: "Related experience", className: "bg-blue-500/10 text-blue-700 border-blue-200", fill: "hsl(215, 90%, 60%)" },
  listed_only: { label: "Listed only", className: "bg-amber-500/10 text-amber-700 border-amber-200", fill: "hsl(45, 90%, 55%)" },
  not_found: { label: "Not evidenced", className: "bg-gray-500/10 text-gray-600 border-gray-200", fill: "hsl(220, 10%, 70%)" },
}

const tooltipStyle = {
  backgroundColor: "var(--background)",
  borderColor: "var(--border)",
  borderRadius: "0.5rem",
  boxShadow: "0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)",
}

function EvidenceBadge({ status }) {
  const e = EVIDENCE[status] || EVIDENCE.not_found
  return <Badge variant="outline" className={cn("text-xs whitespace-nowrap", e.className)}>{e.label}</Badge>
}

function fmt(v, digits = 0) {
  return v === null || v === undefined ? "—" : Number(v).toFixed(digits)
}

export default function ApplicationDetailsPage() {
  const params = useParams()
  const router = useRouter()
  const [application, setApplication] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeSection, setActiveSection] = useState("overview")
  const [note, setNote] = useState("")
  const [saving, setSaving] = useState(false)
  const [showAgent, setShowAgent] = useState(false)

  const fetchApplication = useCallback(async () => {
    try {
      const { data } = await axios.get(`/api/applications/${params.applicationId}`)
      setApplication(data)
      setError(null)
    } catch (err) {
      setError(err.response?.data?.error || "Failed to load application")
    } finally {
      setLoading(false)
    }
  }, [params.applicationId])

  useEffect(() => {
    if (params.applicationId) fetchApplication()
  }, [params.applicationId, fetchApplication])

  // Poll while the analysis is running in the AI service.
  const pending = application && ["queued", "processing"].includes(application.analysisStatus)
  useEffect(() => {
    if (!pending) return
    const t = setInterval(fetchApplication, 4000)
    return () => clearInterval(t)
  }, [pending, fetchApplication])

  const updateStatus = async (status) => {
    setSaving(true)
    try {
      await axios.patch(`/api/applications/${params.applicationId}`, { status })
      await fetchApplication() // refresh, including the status history
    } finally {
      setSaving(false)
    }
  }

  const saveNote = async () => {
    if (!note.trim()) return
    setSaving(true)
    try {
      await axios.patch(`/api/applications/${params.applicationId}`, { note })
      setNote("")
      await fetchApplication()
    } finally {
      setSaving(false)
    }
  }

  const rerunAnalysis = async () => {
    await axios.post(`/api/applications/${params.applicationId}/analyze`)
    setApplication((a) => ({ ...a, analysisStatus: "queued" }))
  }

  const formatDate = (dateString) => {
    if (!dateString) return "N/A"
    return new Date(dateString).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
  }

  if (loading) {
    return (
      <div className="container py-8 max-w-7xl mx-auto">
        <div className="flex items-center space-x-4 mb-8">
          <div className="h-10 w-10 rounded-full bg-muted animate-pulse"></div>
          <div>
            <div className="h-6 w-48 bg-muted rounded animate-pulse"></div>
            <div className="h-4 w-32 bg-muted rounded mt-2 animate-pulse"></div>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="md:col-span-1">
            <div className="h-[200px] bg-muted rounded animate-pulse mb-6"></div>
            <div className="h-[300px] bg-muted rounded animate-pulse"></div>
          </div>
          <div className="md:col-span-2">
            <div className="h-[150px] bg-muted rounded animate-pulse mb-6"></div>
            <div className="h-[400px] bg-muted rounded animate-pulse"></div>
          </div>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="container py-8 max-w-7xl mx-auto">
        <Card className="border-red-200">
          <CardContent className="pt-6">
            <div className="flex flex-col items-center justify-center text-center p-6">
              <AlertCircle className="h-12 w-12 text-red-500 mb-4" />
              <h2 className="text-2xl font-bold text-red-600 mb-2">Error Loading Application</h2>
              <p className="text-muted-foreground mb-4">{error}</p>
              <Button onClick={() => router.back()}>Go Back</Button>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  if (!application) return null

  const ai = application.aiAnalysis || null
  const sections = ai?.section_scores || {}
  const requirements = ai?.requirements || []
  const resume = application.resumeParsed && !application.resumeParsed.unavailable ? application.resumeParsed : null
  const profile = resume?.profile || null
  const resumeHref = `/api/applications/${params.applicationId}/resume`
  const reliability = ai?.quality?.reliability

  const radarData = [
    { subject: "Experience & Projects", A: sections.experience_projects },
    { subject: "Skills", A: sections.skills },
    { subject: "Education", A: sections.education_certifications },
    { subject: "Achievements", A: sections.achievements },
    { subject: "Links (unverified)", A: sections.social_validation },
  ]
    .filter((d) => d.A !== null && d.A !== undefined)
    .map((d) => ({ ...d, A: Math.round(d.A), fullMark: 100 }))

  const barData = [
    { name: "Technical", value: sections.skills, fill: "var(--primary)" },
    { name: "Experience", value: sections.experience_projects, fill: "hsl(215, 90%, 60%)" },
    { name: "Education", value: sections.education_certifications, fill: "hsl(150, 60%, 50%)" },
    { name: "Achievements", value: sections.achievements, fill: "hsl(45, 90%, 60%)" },
    { name: "Links", value: sections.social_validation, fill: "hsl(280, 60%, 60%)" },
  ].filter((d) => d.value !== null && d.value !== undefined)

  const evidenceData = Object.entries(EVIDENCE).map(([key, e]) => ({
    name: e.label,
    value: ai?.evidence_counts?.[key] || 0,
    fill: e.fill,
  }))

  const getStatusColor = (status) => {
    switch (status) {
      case "pending":
        return "bg-yellow-500/10 text-yellow-600"
      case "reviewing":
        return "bg-blue-500/10 text-blue-600"
      case "shortlisted":
        return "bg-green-500/10 text-green-600"
      case "rejected":
        return "bg-red-500/10 text-red-600"
      case "hired":
        return "bg-purple-500/10 text-purple-600"
      default:
        return "bg-gray-500/10 text-gray-600"
    }
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case "shortlisted":
      case "hired":
        return <CheckCircle className="h-4 w-4 mr-1" />
      case "rejected":
        return <XCircle className="h-4 w-4 mr-1" />
      case "pending":
        return <Clock className="h-4 w-4 mr-1" />
      case "reviewing":
        return <User className="h-4 w-4 mr-1" />
      default:
        return null
    }
  }

  const getInitials = (name) =>
    !name ? "NA" : name.split(" ").map((part) => part[0]).join("").toUpperCase()

  const tabs = [
    ["overview", "Overview"],
    ["analysis", "Evidence Analysis"],
    ["resume", "Resume"],
    ["notes", "Notes"],
  ]

  const AnalysisPlaceholder = () => (
    <Card className="mb-6 border-dashed">
      <CardContent className="p-8 text-center">
        {pending ? (
          <>
            <Loader2 className="h-8 w-8 mx-auto mb-3 animate-spin text-primary" />
            <h3 className="font-semibold">Analysis {application.analysisStatus}…</h3>
            <p className="text-sm text-muted-foreground mt-1">
              The agentic pipeline is extracting requirements, retrieving evidence and verifying claims. This page
              refreshes automatically.
            </p>
          </>
        ) : (
          <>
            <AlertCircle className="h-8 w-8 mx-auto mb-3 text-red-500" />
            <h3 className="font-semibold">
              {application.analysisStatus === "failed" ? "Analysis failed" : "No analysis available yet"}
            </h3>
            {application.analysisError && <p className="text-sm text-muted-foreground mt-1">{application.analysisError}</p>}
            <Button className="mt-4" size="sm" onClick={rerunAnalysis}>
              <RefreshCw className="h-4 w-4 mr-2" /> Run analysis
            </Button>
          </>
        )}
      </CardContent>
    </Card>
  )

  return (
    <div className="container py-8 max-w-7xl mx-auto">
      <div className="mb-8">
        <Button variant="ghost" size="sm" asChild className="mb-4 hover:bg-background">
          <Link href={`/admin/companies/${params.id}/jobs/${params.jobId}/applications`}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Applications
          </Link>
        </Button>

        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div className="flex items-center">
            <Avatar className="h-14 w-14 mr-4 border">
              <AvatarFallback className="bg-primary/10 text-primary font-bold">
                {getInitials(application.fullName)}
              </AvatarFallback>
            </Avatar>
            <div>
              <h1 className="text-2xl font-bold">{application.fullName}</h1>
              <div className="flex flex-wrap items-center text-muted-foreground text-sm mt-1">
                <Mail className="h-4 w-4 mr-1" />
                <span className="mr-4">{application.email}</span>
                <Phone className="h-4 w-4 mr-1 ml-1" />
                <span>{application.phone}</span>
              </div>
              {application.job?.title && (
                <p className="text-xs text-muted-foreground mt-1">Applied for {application.job.title}</p>
              )}
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge
              className={`${getStatusColor(application.status)} capitalize px-3 py-1.5 text-sm font-medium flex items-center`}
            >
              {getStatusIcon(application.status)}
              {application.status}
            </Badge>
            <Select value={application.status} onValueChange={updateStatus} disabled={saving}>
              <SelectTrigger className="w-[150px] h-9" aria-label="Change status">
                <SelectValue placeholder="Change Status" />
              </SelectTrigger>
              <SelectContent>
                {STATUS_OPTIONS.map((s) => (
                  <SelectItem key={s} value={s} className="capitalize">
                    {s}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button size="sm" onClick={() => setShowAgent((v) => !v)}>
              <Bot className="h-4 w-4 mr-2" />
              {showAgent ? "Hide Assistant" : "Ask AI Assistant"}
            </Button>
          </div>
        </div>
      </div>

      {showAgent && (
        <div className="mb-6">
          <AIExplainabilityAgent jobId={params.jobId} applicationId={params.applicationId} />
        </div>
      )}

      {/* Navigation */}
      <div className="flex border-b mb-6 overflow-x-auto">
        {tabs.map(([key, label]) => (
          <button
            key={key}
            onClick={() => setActiveSection(key)}
            className={`px-4 py-3 font-medium text-sm whitespace-nowrap ${
              activeSection === key ? "text-primary border-b-2 border-primary" : "text-muted-foreground hover:text-foreground"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {activeSection === "overview" && (
        <>
          {!ai && <AnalysisPlaceholder />}
          {/* Key Metrics */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            <Card className="overflow-hidden border-t-4 border-t-primary">
              <CardContent className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="text-sm font-medium">Evidence Score</div>
                  <div className="bg-primary/10 text-primary p-2 rounded-full">
                    <BarChart3 className="h-4 w-4" />
                  </div>
                </div>
                <div className="text-3xl font-bold">{fmt(ai?.cumulative_ranking_score, 1)}</div>
                <Progress value={ai?.cumulative_ranking_score || 0} className="h-1.5 mt-2" />
                <p className="text-xs text-muted-foreground mt-2">Weighted share of requirements with verified evidence</p>
              </CardContent>
            </Card>

            <Card className="overflow-hidden border-t-4 border-t-blue-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="text-sm font-medium">Semantic Match</div>
                  <div className="bg-blue-500/10 text-blue-600 p-2 rounded-full">
                    <CheckCircle className="h-4 w-4" />
                  </div>
                </div>
                <div className="text-3xl font-bold">{fmt(application.cosine, 2)}</div>
                <Progress value={Math.max(0, (application.cosine || 0) * 100)} className="h-1.5 mt-2" />
                <p className="text-xs text-muted-foreground mt-2">Requirement coverage: best-matching excerpt per requirement (cosine). Not a probability.</p>
              </CardContent>
            </Card>

            <Card className="overflow-hidden border-t-4 border-t-amber-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="text-sm font-medium">Requirements Evidenced</div>
                  <div className="bg-amber-500/10 text-amber-600 p-2 rounded-full">
                    <Award className="h-4 w-4" />
                  </div>
                </div>
                <div className="text-3xl font-bold">
                  {ai ? `${(ai.evidence_counts?.demonstrated || 0) + (ai.evidence_counts?.related || 0)}/${requirements.length}` : "—"}
                </div>
                <Progress
                  value={requirements.length ? (100 * ((ai?.evidence_counts?.demonstrated || 0) + (ai?.evidence_counts?.related || 0))) / requirements.length : 0}
                  className="h-1.5 mt-2"
                />
                <p className="text-xs text-muted-foreground mt-2">Demonstrated or related experience</p>
              </CardContent>
            </Card>

            <Card className="overflow-hidden border-t-4 border-t-green-500">
              <CardContent className="p-6">
                <div className="flex items-center justify-between mb-4">
                  <div className="text-sm font-medium">Applied</div>
                  <div className="bg-green-500/10 text-green-600 p-2 rounded-full">
                    <Calendar className="h-4 w-4" />
                  </div>
                </div>
                <div className="text-lg font-medium">{formatDate(application.createdAt)}</div>
                <div className="flex items-center mt-2">
                  <FileText className="h-4 w-4 text-muted-foreground mr-2" />
                  {application.resumeDoc && (
                    <a href={resumeHref} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline text-sm">
                      View Resume
                    </a>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left Column */}
            <div className="space-y-6">
              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50 pb-3">
                  <CardTitle className="flex items-center text-base">
                    <User className="h-4 w-4 mr-2 text-primary" />
                    Contact Information
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4 p-5">
                  <div className="flex items-center gap-2">
                    <Mail className="h-4 w-4 text-muted-foreground" />
                    <span className="text-sm">{application.email}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Phone className="h-4 w-4 text-muted-foreground" />
                    <span className="text-sm">{application.phone}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Calendar className="h-4 w-4 text-muted-foreground" />
                    <span className="text-sm">Applied {formatDate(application.createdAt)}</span>
                  </div>
                  {[application.githubUrl, application.linkedinUrl, application.portfolioUrl].filter(Boolean).map((u) => (
                    <div key={u} className="flex items-center gap-2">
                      <ExternalLink className="h-4 w-4 text-muted-foreground" />
                      <a href={u} target="_blank" rel="noopener noreferrer" className="text-primary hover:underline text-sm truncate">
                        {u.replace(/^https?:\/\//, "")}
                      </a>
                    </div>
                  ))}
                </CardContent>
              </Card>

              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50 pb-3">
                  <CardTitle className="flex items-center text-base">
                    <AlertCircle className="h-4 w-4 mr-2 text-primary" />
                    Key Observations
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-5">
                  {ai?.key_observations?.length ? (
                    <ul className="space-y-3">
                      {ai.key_observations.map((observation, index) => (
                        <li key={index} className="flex items-start">
                          <div className="mr-3 mt-0.5">
                            <div className="flex items-center justify-center w-5 h-5 rounded-full bg-primary/10 text-primary text-xs font-bold">
                              {index + 1}
                            </div>
                          </div>
                          <p className="text-sm text-muted-foreground">{observation}</p>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-muted-foreground">No observations yet.</p>
                  )}
                </CardContent>
              </Card>

              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50 pb-3">
                  <CardTitle className="flex items-center text-base">
                    <ShieldCheck className="h-4 w-4 mr-2 text-primary" />
                    Assessment Reliability
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-5 space-y-3">
                  {reliability ? (
                    <>
                      <Badge
                        className={cn(
                          "capitalize",
                          reliability.level === "high" && "bg-green-500/10 text-green-700",
                          reliability.level === "medium" && "bg-amber-500/10 text-amber-700",
                          reliability.level === "low" && "bg-red-500/10 text-red-700",
                        )}
                      >
                        {reliability.level} reliability
                      </Badge>
                      <ul className="space-y-1">
                        {reliability.reasons.map((r, i) => (
                          <li key={i} className="text-xs text-muted-foreground">• {r}</li>
                        ))}
                      </ul>
                      {resume?.report?.injection_flags?.length > 0 && (
                        <p className="text-xs text-red-600">
                          The résumé contains instruction-like text aimed at AI systems. It was treated as data and ignored.
                        </p>
                      )}
                    </>
                  ) : (
                    <p className="text-sm text-muted-foreground">Available once the analysis completes.</p>
                  )}
                </CardContent>
              </Card>

              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50 pb-3">
                  <CardTitle className="flex items-center text-base">
                    <Star className="h-4 w-4 mr-2 text-primary" />
                    Evidence Coverage
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-5 space-y-2">
                  {[
                    ["Technical Skills", sections.skills],
                    ["Experience & Projects", sections.experience_projects],
                    ["Education", sections.education_certifications],
                    ["Achievements", sections.achievements],
                  ].map(([label, value]) => (
                    <div key={label} className="flex items-center justify-between">
                      <span className="text-xs text-muted-foreground">{label}</span>
                      {value === null || value === undefined ? (
                        <span className="text-xs text-muted-foreground italic">Not required by job</span>
                      ) : (
                        <div className="flex">
                          {Array(5)
                            .fill(0)
                            .map((_, i) => (
                              <Star
                                key={i}
                                className={cn(
                                  "h-3 w-3",
                                  i < Math.round(value / 20) ? "text-amber-500 fill-amber-500" : "text-muted stroke-muted-foreground",
                                )}
                              />
                            ))}
                        </div>
                      )}
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>

            {/* Right Column - Charts & Analysis */}
            <div className="lg:col-span-2 space-y-6">
              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50">
                  <CardTitle className="flex items-center text-base">
                    <BarChart3 className="h-4 w-4 mr-2 text-primary" />
                    Skill Breakdown
                  </CardTitle>
                  <CardDescription>Section scores computed from verified résumé evidence</CardDescription>
                </CardHeader>
                <CardContent className="p-5">
                  {radarData.length >= 3 ? (
                    <div className="h-[400px] w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarData}>
                          <PolarGrid stroke="#e5e7eb" />
                          <PolarAngleAxis dataKey="subject" tick={{ fill: "var(--foreground)", fontSize: 12 }} />
                          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: "var(--foreground)", fontSize: 10 }} />
                          <Radar name="Score" dataKey="A" stroke="var(--primary)" fill="var(--primary)" fillOpacity={0.4} />
                          <Tooltip formatter={(value) => [`${value}/100`, "Score"]} contentStyle={tooltipStyle} itemStyle={{ color: "var(--foreground)" }} />
                        </RadarChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <p className="text-sm text-muted-foreground">Section scores will appear after analysis.</p>
                  )}
                </CardContent>
              </Card>

              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50">
                  <CardTitle className="flex items-center text-base">
                    <FileText className="h-4 w-4 mr-2 text-primary" />
                    AI Analysis Summary
                  </CardTitle>
                  <CardDescription>Generated only from verified findings</CardDescription>
                </CardHeader>
                <CardContent className="p-5 space-y-4">
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    {ai?.grouped_summary || "The summary appears once the analysis completes."}
                  </p>
                  {ai?.strengths?.length > 0 && (
                    <div>
                      <h4 className="text-sm font-semibold mb-2">Demonstrated strengths</h4>
                      <ul className="space-y-1">
                        {ai.strengths.map((s, i) => (
                          <li key={i} className="text-sm text-muted-foreground">
                            • {s.text}{" "}
                            <span className="font-mono text-[10px] text-primary">[{s.evidence_ids.join(", ")}]</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </CardContent>
                <CardFooter className="border-t bg-muted/30 px-5 py-3">
                  <div className="flex items-center text-xs text-muted-foreground">
                    <AlertCircle className="h-3 w-3 mr-2" />
                    AI-generated evidence summary. It supports, and does not replace, the recruiter's judgement.
                  </div>
                </CardFooter>
              </Card>
            </div>
          </div>
        </>
      )}

      {/* Evidence Analysis Tab */}
      {activeSection === "analysis" && (
        <div className="space-y-6">
          {!ai ? (
            <AnalysisPlaceholder />
          ) : (
            <>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <BarChart3 className="h-4 w-4 mr-2 text-primary" />
                      Score Breakdown
                    </CardTitle>
                    <CardDescription>Per-section evidence coverage (0–100)</CardDescription>
                  </CardHeader>
                  <CardContent className="p-5">
                    <div className="h-[300px]">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={barData} layout="vertical" margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} />
                          <XAxis type="number" domain={[0, 100]} />
                          <YAxis dataKey="name" type="category" width={100} />
                          <Tooltip formatter={(value) => [`${Number(value).toFixed(1)}`, "Score"]} contentStyle={tooltipStyle} />
                          <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                            {barData.map((entry, index) => (
                              <Cell key={`cell-${index}`} fill={entry.fill} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </CardContent>
                </Card>

                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <Award className="h-4 w-4 mr-2 text-primary" />
                      Evidence by Requirement
                    </CardTitle>
                    <CardDescription>How many job requirements fall in each evidence tier</CardDescription>
                  </CardHeader>
                  <CardContent className="p-5">
                    <div className="h-[300px]">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={evidenceData} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" vertical={false} />
                          <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                          <YAxis allowDecimals={false} />
                          <Tooltip contentStyle={tooltipStyle} />
                          <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                            {evidenceData.map((entry, index) => (
                              <Cell key={`ev-${index}`} fill={entry.fill} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </CardContent>
                </Card>
              </div>

              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50">
                  <CardTitle className="flex items-center text-base">
                    <Quote className="h-4 w-4 mr-2 text-primary" />
                    Requirement-by-Requirement Evidence
                  </CardTitle>
                  <CardDescription>
                    Each finding cites résumé excerpts. Verification rejected any claim it could not trace to the text.
                    &ldquo;Not evidenced&rdquo; means the résumé doesn&apos;t show it, not that the candidate lacks it.
                  </CardDescription>
                </CardHeader>
                <CardContent className="p-0">
                  <div className="divide-y">
                    {requirements.map((r) => (
                      <div key={r.id} className="p-5">
                        <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-2">
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="font-mono text-xs text-muted-foreground">{r.id}</span>
                              <span className="text-sm font-semibold">{r.text}</span>
                            </div>
                            <div className="flex gap-2 mt-1">
                              <Badge variant="outline" className="text-[10px] capitalize">{r.importance}</Badge>
                              <Badge variant="outline" className="text-[10px] capitalize">{r.kind}</Badge>
                            </div>
                          </div>
                          <EvidenceBadge status={r.status} />
                        </div>
                        {r.quote && (
                          <blockquote className="mt-3 border-l-2 border-primary/30 pl-3 text-sm italic text-muted-foreground">
                            &ldquo;{r.quote}&rdquo;
                            <span className="not-italic font-mono text-[10px] text-primary ml-2">
                              {r.evidence.map((e) => `${e.id} · ${e.section}`).join(", ")}
                            </span>
                          </blockquote>
                        )}
                        {r.echo?.length > 0 && (
                          <p className="mt-2 inline-flex items-center rounded-md bg-amber-50 px-2 py-1 text-xs text-amber-800 border border-amber-200" data-testid="jd-echo">
                            Mirrors the job ad: &ldquo;{r.echo[0]}&rdquo; · ask for a concrete example
                          </p>
                        )}
                        {r.rationale && <p className="mt-2 text-xs text-muted-foreground">{r.rationale}</p>}
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <Briefcase className="h-4 w-4 mr-2 text-blue-500" />
                      Most Relevant Projects & Roles
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="p-5 space-y-4">
                    {ai.relevant_projects?.length ? (
                      ai.relevant_projects.map((p, i) => (
                        <div key={i}>
                          <h4 className="text-sm font-semibold">{p.title || "Project"}</h4>
                          <p className="text-xs text-muted-foreground mt-1">{p.why_relevant}</p>
                          {p.quote && (
                            <p className="text-xs italic mt-1 border-l-2 border-blue-200 pl-2">
                              &ldquo;{p.quote}&rdquo; <span className="font-mono not-italic text-primary">[{p.evidence_ids.join(", ")}]</span>
                            </p>
                          )}
                        </div>
                      ))
                    ) : (
                      <p className="text-sm text-muted-foreground">No project was verified as directly relevant.</p>
                    )}
                    {ai.achievements?.length > 0 && (
                      <>
                        <Separator />
                        <h4 className="text-sm font-semibold flex items-center">
                          <Trophy className="h-4 w-4 mr-2 text-amber-500" /> Verified achievements
                        </h4>
                        {ai.achievements.map((a, i) => (
                          <p key={i} className="text-xs text-muted-foreground">
                            • {a.quote} <span className="font-mono text-primary">[{a.evidence_ids.join(", ")}]</span>
                          </p>
                        ))}
                      </>
                    )}
                  </CardContent>
                </Card>

                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <HelpCircle className="h-4 w-4 mr-2 text-primary" />
                      Clarify in Interview
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="p-5 space-y-4">
                    {ai.clarifications?.length > 0 && (
                      <ul className="space-y-2">
                        {ai.clarifications.map((c, i) => (
                          <li key={i} className="text-sm">
                            <span className="font-medium">{c.requirement}</span>
                            <p className="text-xs text-muted-foreground">{c.what_to_clarify}</p>
                          </li>
                        ))}
                      </ul>
                    )}
                    <Separator />
                    <h4 className="text-sm font-semibold">Suggested questions</h4>
                    <ol className="space-y-2 list-decimal list-inside">
                      {(ai.interview_questions || []).map((q, i) => (
                        <li key={i} className="text-sm text-muted-foreground">
                          {q.question}
                          {q.purpose && <span className="block text-[11px] ml-5 text-muted-foreground/80">{q.purpose}</span>}
                        </li>
                      ))}
                    </ol>
                  </CardContent>
                </Card>
              </div>

              <Card className="overflow-hidden border-none shadow-md">
                <CardHeader className="bg-muted/50">
                  <CardTitle className="flex items-center text-base">
                    <GitBranch className="h-4 w-4 mr-2 text-primary" />
                    Agentic Pipeline Trace
                  </CardTitle>
                  <CardDescription>
                    LangGraph nodes executed for this analysis ({ai.pipeline_version}, {Math.round((ai.duration_ms || 0) / 1000)}s)
                  </CardDescription>
                </CardHeader>
                <CardContent className="p-5">
                  <div className="flex flex-wrap gap-2">
                    {(ai.trace || []).map((t, i) => (
                      <div key={i} className="border rounded-md px-3 py-2 text-xs">
                        <div className="font-mono font-medium">{t.node}</div>
                        <div className="text-muted-foreground">
                          {t.mode} · {(t.ms / 1000).toFixed(1)}s
                        </div>
                        {t.note && <div className="text-[10px] text-muted-foreground max-w-[180px] truncate">{t.note}</div>}
                      </div>
                    ))}
                  </div>
                  <Separator className="my-4" />
                  <div className="grid md:grid-cols-2 gap-4 text-xs text-muted-foreground">
                    <div>
                      <h4 className="font-semibold text-foreground mb-1">How the score is computed</h4>
                      <ul className="space-y-1">
                        {(ai.method?.notes || []).map((n, i) => (
                          <li key={i}>• {n}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <h4 className="font-semibold text-foreground mb-1">Verification & quality checks</h4>
                      <p>
                        {ai.quality?.corrections?.length || 0} correction(s) applied, {ai.quality?.flags?.length || 0} flag(s),{" "}
                        {ai.quality?.retries || 0} specialist retr{ai.quality?.retries === 1 ? "y" : "ies"}.
                      </p>
                      <ul className="mt-1 space-y-1">
                        {(ai.quality?.corrections || []).slice(0, 6).map((c, i) => (
                          <li key={i}>
                            • {c.requirement_id || c.specialist}: {c.issue.replaceAll("_", " ")} → {c.action}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </CardContent>
                <CardFooter className="border-t bg-muted/30 px-5 py-3 justify-between">
                  <div className="flex items-center text-xs text-muted-foreground">
                    <AlertCircle className="h-3 w-3 mr-2" />
                    Generated {formatDate(ai.generated_at)}. Re-run after the job description or résumé changes.
                  </div>
                  <Button variant="outline" size="sm" onClick={rerunAnalysis} disabled={pending}>
                    <RefreshCw className="h-3 w-3 mr-2" /> Re-run analysis
                  </Button>
                </CardFooter>
              </Card>
            </>
          )}
        </div>
      )}

      {/* Resume Tab */}
      {activeSection === "resume" && (
        <div className="space-y-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-bold">Resume Overview</h2>
            <div className="flex space-x-2">
              <Button variant="outline" size="sm" className="flex items-center" asChild>
                <a href={resumeHref} download>
                  <Download className="h-4 w-4 mr-2" />
                  Download
                </a>
              </Button>
              <Button size="sm" className="flex items-center" asChild>
                <a href={resumeHref} target="_blank" rel="noopener noreferrer">
                  <ExternalLink className="h-4 w-4 mr-2" />
                  Open Original
                </a>
              </Button>
            </div>
          </div>

          {!resume ? (
            <Card>
              <CardContent className="p-6 text-sm text-muted-foreground">
                {application.resumeParsed?.error || "No processed résumé is attached to this application."}
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="space-y-6">
                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <User className="h-4 w-4 mr-2 text-primary" />
                      Skills
                    </CardTitle>
                    <CardDescription>As written in the résumé</CardDescription>
                  </CardHeader>
                  <CardContent className="p-5">
                    <div className="flex flex-wrap gap-2">
                      {(profile?.skills || []).map((skill, index) => (
                        <Badge key={index} variant="secondary" className="font-normal">
                          {skill.name}
                        </Badge>
                      ))}
                      {!profile?.skills?.length && <p className="text-sm text-muted-foreground">No skills section found.</p>}
                    </div>
                  </CardContent>
                </Card>

                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <GraduationCap className="h-4 w-4 mr-2 text-primary" />
                      Education & Certifications
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="p-5">
                    <div className="space-y-4">
                      {(profile?.education || []).map((edu, index) => (
                        <div key={index} className="border-l-2 border-primary/20 pl-4 py-1">
                          <h3 className="text-sm font-semibold">{edu.title || edu.summary}</h3>
                          <p className="text-xs text-muted-foreground">{edu.organization}</p>
                          {edu.dates && <p className="text-xs text-muted-foreground mt-1">{edu.dates}</p>}
                        </div>
                      ))}
                      {(profile?.certifications || []).map((c, index) => (
                        <p key={`c-${index}`} className="text-xs text-muted-foreground">• {c.text}</p>
                      ))}
                    </div>
                  </CardContent>
                </Card>

                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <ShieldCheck className="h-4 w-4 mr-2 text-primary" />
                      Parsing Report
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="p-5 text-xs text-muted-foreground space-y-1">
                    <p>Confidence: {resume.report?.confidence}</p>
                    <p>Pages: {resume.pages} · Excerpts: {resume.report?.chunk_count}</p>
                    <p>Sections: {resume.report?.sections_found?.join(", ")}</p>
                    {resume.report?.warnings?.map((w, i) => (
                      <p key={i} className="text-amber-700">⚠ {w}</p>
                    ))}
                  </CardContent>
                </Card>
              </div>

              <div className="lg:col-span-2 space-y-6">
                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <Briefcase className="h-4 w-4 mr-2 text-primary" />
                      Work Experience & Projects
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="p-5">
                    <div className="space-y-6">
                      {[...(profile?.experience || []), ...(profile?.projects || []).map((p) => ({ ...p, isProject: true }))].map(
                        (exp, index) => (
                          <div key={index} className="relative pl-6 pb-2">
                            <div className="absolute top-0 left-0 h-full w-0.5 bg-primary/20"></div>
                            <div className="absolute top-1 left-[-4px] w-2 h-2 rounded-full bg-primary"></div>
                            <h3 className="text-sm font-semibold">
                              {exp.title || (exp.isProject ? "Project" : "Role")}
                              {exp.isProject && <Badge variant="outline" className="ml-2 text-[10px]">Project</Badge>}
                            </h3>
                            <div className="flex items-center mt-1">
                              {exp.organization && <span className="text-xs font-medium">{exp.organization}</span>}
                              {exp.organization && exp.dates && <span className="mx-2 text-xs text-muted-foreground">•</span>}
                              {exp.dates && <span className="text-xs text-muted-foreground">{exp.dates}</span>}
                            </div>
                            <p className="text-sm text-muted-foreground mt-2">{exp.summary}</p>
                            <p className="font-mono text-[10px] text-primary mt-1">{exp.evidence_ids?.join(", ")}</p>
                          </div>
                        ),
                      )}
                    </div>
                  </CardContent>
                </Card>

                <Card className="overflow-hidden border-none shadow-md">
                  <CardHeader className="bg-muted/50">
                    <CardTitle className="flex items-center text-base">
                      <Quote className="h-4 w-4 mr-2 text-primary" />
                      Source Excerpts
                    </CardTitle>
                    <CardDescription>The exact text every finding cites (E-numbers)</CardDescription>
                  </CardHeader>
                  <CardContent className="p-5 max-h-[420px] overflow-y-auto space-y-2">
                    {resume.chunks.map((c) => (
                      <div key={c.id} className="text-xs flex gap-2">
                        <span className="font-mono text-primary w-10 shrink-0">{c.id}</span>
                        <span className="text-muted-foreground w-24 shrink-0 capitalize">{c.section}</span>
                        <span className="whitespace-pre-wrap">{c.text}</span>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Notes Tab */}
      {activeSection === "notes" && (
        <div className="space-y-6">
          <Card className="overflow-hidden border-none shadow-md">
            <CardHeader className="bg-muted/50">
              <CardTitle className="flex items-center text-base">
                <MessageSquare className="h-4 w-4 mr-2 text-primary" />
                Add Note
              </CardTitle>
            </CardHeader>
            <CardContent className="p-5">
              <Textarea
                placeholder="Add your notes about this candidate..."
                className="min-h-[100px]"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
              <div className="flex justify-end mt-4">
                <Button onClick={saveNote} disabled={saving || !note.trim()}>
                  {saving && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                  Save Note
                </Button>
              </div>
            </CardContent>
          </Card>

          {application.statusHistory?.length > 0 && (
            <Card className="overflow-hidden border-none shadow-md">
              <CardHeader className="bg-muted/50">
                <CardTitle className="flex items-center text-base">
                  <Clock className="h-4 w-4 mr-2 text-primary" />
                  Status History
                </CardTitle>
                <CardDescription>Every status change is a recorded human decision</CardDescription>
              </CardHeader>
              <CardContent className="p-5 space-y-2">
                {[...application.statusHistory].reverse().map((h, i) => (
                  <p key={i} className="text-sm text-muted-foreground">
                    <span className="capitalize">{h.from || "—"}</span> → <span className="capitalize font-medium">{h.to}</span> by{" "}
                    {h.by} on {formatDate(h.at)}
                  </p>
                ))}
              </CardContent>
            </Card>
          )}

          <div className="space-y-4">
            <h3 className="text-lg font-semibold">Previous Notes</h3>
            {!application.notes?.length && <p className="text-sm text-muted-foreground">No notes yet.</p>}
            {[...(application.notes || [])].reverse().map((n, index) => (
              <Card key={index} className="overflow-hidden border-none shadow-md">
                <CardContent className="p-5">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center">
                      <Avatar className="h-8 w-8 mr-2">
                        <AvatarFallback className="bg-primary/10 text-primary text-xs">{getInitials(n.author)}</AvatarFallback>
                      </Avatar>
                      <span className="text-sm font-medium">{n.author}</span>
                    </div>
                    <span className="text-xs text-muted-foreground">{formatDate(n.createdAt)}</span>
                  </div>
                  <p className="text-sm text-muted-foreground whitespace-pre-wrap">{n.content}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
