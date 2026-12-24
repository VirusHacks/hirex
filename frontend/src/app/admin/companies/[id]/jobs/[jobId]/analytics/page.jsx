"use client"

import { useEffect, useMemo, useState } from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowLeft, Loader2, Search, AlertCircle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import {
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  LineChart, Line, ResponsiveContainer,
} from "recharts"

const SECTIONS = [
  ["experience_projects", "Experience & Projects"],
  ["skills", "Skills"],
  ["education_certifications", "Education & Certifications"],
  ["achievements", "Achievements"],
  ["social_validation", "Links (unverified)"],
]

export default function ApplicationAnalyticsPage() {
  const params = useParams()
  const [applications, setApplications] = useState([])
  const [job, setJob] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [selectedApplication, setSelectedApplication] = useState(null)
  const [compareApplication, setCompareApplication] = useState("none")
  const [scope, setScope] = useState("company")
  const [search, setSearch] = useState({ loading: false, data: null, error: null })

  useEffect(() => {
    fetch(`/api/jobs/${params.jobId}/applications`)
      .then(async (r) => {
        const data = await r.json()
        if (!r.ok) throw new Error(data.error || "Failed to load applications")
        const scored = (data.applications || []).filter((a) => a.aiAnalysis?.section_scores)
        setApplications(scored)
        setJob(data.job)
        if (scored.length) {
          const top = [...scored].sort((a, b) => b.aiAnalysis.cumulative_ranking_score - a.aiAnalysis.cumulative_ranking_score)
          setSelectedApplication(top[0]._id)
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [params.jobId])

  const runSearch = async (s = scope) => {
    setSearch({ loading: true, data: null, error: null })
    try {
      const r = await fetch(`/api/jobs/${params.jobId}/candidates?scope=${s}&top_k=10`)
      const data = await r.json()
      if (!r.ok) throw new Error(data.error || "Search failed")
      setSearch({ loading: false, data, error: null })
    } catch (e) {
      setSearch({ loading: false, data: null, error: e.message })
    }
  }

  const applicationData = applications.find((app) => app._id === selectedApplication)
  const compareData = applications.find((app) => app._id === compareApplication)

  const cumulativeScoreData = useMemo(
    () =>
      applications
        .map((app) => ({
          name: app.fullName,
          score: app.aiAnalysis.cumulative_ranking_score,
          similarity: app.cosine != null ? Math.round(app.cosine * 100) : null,
          status: app.status,
        }))
        .sort((a, b) => b.score - a.score),
    [applications],
  )

  const radarData = SECTIONS.map(([key, subject]) => ({
    subject,
    score: applicationData?.aiAnalysis.section_scores[key] ?? 0,
    compare: compareData?.aiAnalysis.section_scores[key] ?? 0,
    fullMark: 100,
  })).filter((d, i) => {
    const key = SECTIONS[i][0]
    return applicationData?.aiAnalysis.section_scores[key] != null || compareData?.aiAnalysis.section_scores[key] != null
  })

  if (loading) {
    return (
      <div className="container py-16 flex justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  return (
    <div className="container py-8">
      <div className="mb-6">
        <Button variant="ghost" size="sm" asChild className="mb-4">
          <Link href={`/admin/companies/${params.id}/jobs/${params.jobId}/applications`}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Applications
          </Link>
        </Button>

        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-6">
          <div>
            <h1 className="text-2xl font-bold">Application Analytics</h1>
            <p className="text-muted-foreground">
              {job?.title ? `${job.title} · ` : ""}Evidence-based insights for {applications.length} analysed application
              {applications.length === 1 ? "" : "s"}
            </p>
          </div>
        </div>
        {error && (
          <p className="text-sm text-red-600 flex items-center">
            <AlertCircle className="h-4 w-4 mr-2" /> {error}
          </p>
        )}
      </div>

      <div className="grid grid-cols-1 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Applicant Ranking by Evidence Score</CardTitle>
            <CardDescription>
              Evidence score (share of job requirements with verified résumé evidence) alongside semantic match (requirement coverage) ×100
            </CardDescription>
          </CardHeader>
          <CardContent>
            {cumulativeScoreData.length ? (
              <div className="h-[400px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={cumulativeScoreData} margin={{ top: 20, right: 30, left: 20, bottom: 70 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" angle={-45} textAnchor="end" height={70} />
                    <YAxis domain={[0, 100]} label={{ value: "Score", angle: -90, position: "insideLeft" }} />
                    <Tooltip
                      formatter={(value, name) => [value == null ? "—" : Number(value).toFixed(1), name]}
                      labelFormatter={(label) => `Applicant: ${label}`}
                    />
                    <Legend verticalAlign="top" height={36} />
                    <Line type="monotone" dataKey="score" name="Evidence score" stroke="var(--chart-1)" strokeWidth={2}
                      dot={{ r: 6, fill: "var(--chart-1)" }} activeDot={{ r: 8 }} />
                    <Line type="monotone" dataKey="similarity" name="Semantic match ×100" stroke="var(--chart-2)"
                      strokeWidth={2} strokeDasharray="5 5" dot={{ r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No analysed applications yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <CardTitle>Applicant Skill Breakdown</CardTitle>
              <CardDescription>Section scores from verified evidence. Pick a second applicant to compare.</CardDescription>
            </div>
            <div className="flex gap-2">
              <Select value={selectedApplication || ""} onValueChange={setSelectedApplication}>
                <SelectTrigger className="w-[200px]">
                  <SelectValue placeholder="Select applicant" />
                </SelectTrigger>
                <SelectContent>
                  {applications.map((app) => (
                    <SelectItem key={app._id} value={app._id}>
                      {app.fullName}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Select value={compareApplication} onValueChange={setCompareApplication}>
                <SelectTrigger className="w-[200px]">
                  <SelectValue placeholder="Compare with" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">No comparison</SelectItem>
                  {applications
                    .filter((a) => a._id !== selectedApplication)
                    .map((app) => (
                      <SelectItem key={app._id} value={app._id}>
                        {app.fullName}
                      </SelectItem>
                    ))}
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {applicationData ? (
              <>
                <div className="h-[400px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart cx="50%" cy="50%" outerRadius="80%" data={radarData}>
                      <PolarGrid />
                      <PolarAngleAxis dataKey="subject" />
                      <PolarRadiusAxis angle={30} domain={[0, 100]} />
                      <Radar name={applicationData.fullName} dataKey="score" stroke="var(--chart-2)"
                        fill="var(--chart-2)" fillOpacity={0.6} />
                      {compareData && (
                        <Radar name={compareData.fullName} dataKey="compare" stroke="var(--chart-1)"
                          fill="var(--chart-1)" fillOpacity={0.3} />
                      )}
                      <Tooltip formatter={(value) => [`${Number(value).toFixed(1)}`, "Score"]} />
                      <Legend />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
                <div className={`mt-4 grid gap-6 ${compareData ? "md:grid-cols-2" : ""}`}>
                  {[applicationData, compareData].filter(Boolean).map((app) => (
                    <div key={app._id} className="space-y-2">
                      <h3 className="font-medium text-lg">
                        <Link className="hover:underline" href={`/admin/companies/${params.id}/jobs/${params.jobId}/applications/${app._id}`}>
                          {app.fullName}
                        </Link>
                      </h3>
                      <p className="text-sm text-muted-foreground">{app.aiAnalysis.grouped_summary}</p>
                      <div className="mt-2">
                        <h4 className="font-medium">Key Observations:</h4>
                        <ul className="list-disc pl-5 mt-1 text-sm">
                          {(app.aiAnalysis.key_observations || []).map((observation, index) => (
                            <li key={index} className="text-muted-foreground">
                              {observation}
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <p className="text-sm text-muted-foreground">No analysed applications yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <CardTitle>Semantic Talent Search</CardTitle>
              <CardDescription>
                Job → candidates retrieval over the vector index (Qdrant, all-MiniLM-L6-v2), re-ranked by how well each
                résumé covers this job&apos;s requirements. &ldquo;Company pool&rdquo; also finds people who applied to your
                other roles.
              </CardDescription>
            </div>
            <div className="flex gap-2">
              <Select value={scope} onValueChange={(v) => { setScope(v); if (search.data) runSearch(v) }}>
                <SelectTrigger className="w-[180px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="company">Company talent pool</SelectItem>
                  <SelectItem value="job">This job&apos;s applicants</SelectItem>
                </SelectContent>
              </Select>
              <Button onClick={() => runSearch()} disabled={search.loading}>
                {search.loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Search className="h-4 w-4 mr-2" />}
                Find candidates
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {search.error && <p className="text-sm text-red-600">{search.error}</p>}
            {!search.data && !search.error && (
              <p className="text-sm text-muted-foreground">Run a search to retrieve the most relevant résumés for this job.</p>
            )}
            {search.data && (
              <div className="space-y-4">
                {search.data.results.length === 0 && <p className="text-sm text-muted-foreground">No indexed candidates found.</p>}
                {search.data.results.map((r, i) => (
                  <div key={r.applicationId} className="border rounded-lg p-4">
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-2">
                      <div>
                        <span className="text-muted-foreground mr-2">#{i + 1}</span>
                        <Link
                          className="font-medium hover:underline"
                          href={`/admin/companies/${params.id}/jobs/${r.appliedJobId}/applications/${r.applicationId}`}
                        >
                          {r.name}
                        </Link>
                        {r.appliedJobId !== params.jobId && (
                          <Badge variant="outline" className="ml-2 text-xs">Applied to: {r.appliedFor}</Badge>
                        )}
                      </div>
                      <div className="flex gap-2 text-xs">
                        <Badge variant="secondary">Coverage {(r.requirementCoverage * 100).toFixed(0)}</Badge>
                        <Badge variant="outline">Similarity {r.similarity.toFixed(2)}</Badge>
                      </div>
                    </div>
                    <div className="mt-3 space-y-1">
                      <p className="text-xs font-medium text-muted-foreground">Why it was retrieved: closest résumé excerpts</p>
                      {r.topMatches.map((m) => (
                        <p key={m.requirement_id} className="text-xs">
                          <span className="font-medium">{m.requirement}</span>
                          <span className="text-muted-foreground"> ↔ &ldquo;{m.excerpt.slice(0, 140)}&rdquo; </span>
                          <span className="font-mono text-primary">({m.similarity.toFixed(2)}, {m.section})</span>
                        </p>
                      ))}
                    </div>
                  </div>
                ))}
                <p className="text-xs text-muted-foreground">{search.data.note}</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
