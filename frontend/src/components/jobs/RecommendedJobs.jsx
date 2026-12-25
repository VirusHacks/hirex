"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { Sparkles, Loader2, ChevronDown, ChevronUp } from "lucide-react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import ResumeCheck from "@/components/jobs/ResumeCheck"

// Candidate → jobs semantic retrieval (HireX AI service). Explains each match with the résumé
// excerpts closest to the job's requirements, and shows the least-covered requirements as gaps.
export default function RecommendedJobs({ jobs = [], onApply }) {
  const [state, setState] = useState({ loading: true, data: null, error: null })
  const [open, setOpen] = useState(null)

  useEffect(() => {
    fetch("/api/recommendations?top_k=4")
      .then(async (r) => {
        const data = await r.json()
        if (r.status === 401) return setState({ loading: false, data: null, error: null })
        if (!r.ok) throw new Error(data.error || "Recommendations unavailable")
        setState({ loading: false, data, error: null })
      })
      .catch((e) => setState({ loading: false, data: null, error: e.message }))
  }, [])

  if (state.loading) {
    return (
      <div className="mb-8 flex items-center text-sm text-muted-foreground">
        <Loader2 className="h-4 w-4 mr-2 animate-spin" /> Finding roles that match your résumé…
      </div>
    )
  }
  if (!state.data && !state.error) return null

  return (
    <Card className="mb-8 border-primary/20">
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center text-lg">
          <Sparkles className="h-5 w-5 mr-2 text-primary" /> Recommended for you
        </CardTitle>
        <CardDescription>
          Semantic matches between your résumé and open roles. Similarity ranks relevance; it does not predict outcomes.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {state.error && <p className="text-sm text-muted-foreground">{state.error}</p>}
        {state.data?.reason === "no_resume" && (
          <p className="text-sm text-muted-foreground">
            Upload your résumé on your{" "}
            <Link href="/dashboard" className="text-primary underline">
              dashboard
            </Link>{" "}
            to get personalised recommendations.
          </p>
        )}
        <div className="grid gap-3 md:grid-cols-2">
          {(state.data?.results || []).map((r) => {
            const full = jobs.find((j) => j._id === r.jobId) || { _id: r.jobId, title: r.title, company: { name: r.company } }
            const expanded = open === r.jobId
            return (
              <div key={r.jobId} className="border rounded-lg p-4">
                <div className="flex justify-between gap-2">
                  <div>
                    <h3 className="font-semibold">{r.title}</h3>
                    <p className="text-sm text-muted-foreground">
                      {r.company} · {r.location}
                    </p>
                  </div>
                  <div className="text-right">
                    <Badge variant="secondary">Similarity {r.similarity.toFixed(2)}</Badge>
                    <p className="text-[11px] text-muted-foreground mt-1">
                      Requirement coverage {(r.requirementCoverage * 100).toFixed(0)}
                    </p>
                  </div>
                </div>
                <button
                  className="mt-2 text-xs text-primary flex items-center"
                  onClick={() => setOpen(expanded ? null : r.jobId)}
                >
                  Why this match? {expanded ? <ChevronUp className="h-3 w-3 ml-1" /> : <ChevronDown className="h-3 w-3 ml-1" />}
                </button>
                {expanded && (
                  <div className="mt-2 space-y-2 text-xs">
                    {r.topMatches.map((m) => (
                      <p key={m.requirement_id}>
                        <span className="font-medium">{m.requirement}</span>
                        <span className="text-muted-foreground"> ↔ &ldquo;{m.excerpt.slice(0, 120)}&rdquo;</span>
                      </p>
                    ))}
                    {r.weakest?.length > 0 && (
                      <div className="pt-1 border-t">
                        <p className="font-medium">Least evidenced in your résumé:</p>
                        {r.weakest.map((m) => (
                          <p key={m.requirement_id} className="text-muted-foreground">• {m.requirement}</p>
                        ))}
                      </div>
                    )}
                  </div>
                )}
                <div className="mt-3 flex gap-2">
                  <ResumeCheck jobId={r.jobId} jobTitle={r.title} />
                  {onApply && (
                    <Button size="sm" onClick={() => onApply(full)}>
                      Apply
                    </Button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
}
