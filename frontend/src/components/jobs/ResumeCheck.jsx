"use client"

import { useState } from "react"
import { ClipboardCheck, Loader2, CheckCircle2, CircleDot, ListChecks, CircleSlash } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog"

// Candidate self-check against one job: the same evidence pipeline recruiters see, run on the candidate's own
// profile résumé, with an honest tip per requirement (see hirex/service.py check_resume).
const TIER = {
  demonstrated: { label: "Demonstrated", cls: "bg-green-100 text-green-700", Icon: CheckCircle2 },
  related: { label: "Related", cls: "bg-blue-100 text-blue-700", Icon: CircleDot },
  listed_only: { label: "Listed only", cls: "bg-amber-100 text-amber-700", Icon: ListChecks },
  not_found: { label: "Not found", cls: "bg-gray-100 text-gray-600", Icon: CircleSlash },
}

export default function ResumeCheck({ jobId, jobTitle, size = "sm" }) {
  const [open, setOpen] = useState(false)
  const [state, setState] = useState({ loading: false, data: null, error: null })

  const run = async () => {
    setOpen(true)
    if (state.data) return
    setState({ loading: true, data: null, error: null })
    try {
      const res = await fetch(`/api/jobs/${jobId}/check`, { method: "POST" })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || "The check could not be completed.")
      setState({ loading: false, data, error: null })
    } catch (e) {
      setState({ loading: false, data: null, error: e.message })
    }
  }

  const d = state.data
  const improve = new Set(d?.improve_first || [])
  return (
    <>
      <Button size={size} variant="outline" onClick={run} data-testid="resume-check">
        <ClipboardCheck className="h-4 w-4 mr-1.5" /> Check my résumé
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Your résumé vs {d?.job?.title || jobTitle}</DialogTitle>
            <DialogDescription>
              The same evidence check recruiters see. Each requirement cites the line of your résumé it relied on.
            </DialogDescription>
          </DialogHeader>
          {state.loading && (
            <div className="flex items-center gap-2 py-10 justify-center text-muted-foreground" data-testid="resume-check-loading">
              <Loader2 className="h-5 w-5 animate-spin" /> Reading your résumé against each requirement… about 15 seconds
            </div>
          )}
          {state.error && <p className="text-sm text-red-600 py-4">{state.error}</p>}
          {d?.status === "no_resume" && (
            <p className="text-sm py-4">Upload your résumé on your dashboard first, then run the check.</p>
          )}
          {d?.status === "ok" && (
            <div className="space-y-4" data-testid="resume-check-result">
              <div className="flex items-center gap-6 rounded-lg border p-4">
                <div>
                  <p className="text-xs text-muted-foreground">Evidence score</p>
                  <p className="text-3xl font-bold">{d.score.toFixed(1)}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(TIER).map(([k, t]) => (
                    <Badge key={k} variant="secondary" className={t.cls}>
                      {d.counts?.[k] ?? 0} {t.label.toLowerCase()}
                    </Badge>
                  ))}
                </div>
              </div>
              {d.jd_echo?.notable && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900" data-testid="jd-echo-banner">
                  Your résumé repeats this job ad&apos;s own phrases in {d.jd_echo.count} places. Only about 2% of real
                  résumés do this twice or more; recruiters see it and will ask about those lines.
                </div>
              )}
              <div className="divide-y rounded-lg border">
                {d.requirements.map((r) => {
                  const t = TIER[r.status] || TIER.not_found
                  return (
                    <div key={r.id} className={`p-3 ${improve.has(r.id) ? "bg-amber-50/60" : ""}`}>
                      <div className="flex items-start justify-between gap-3">
                        <p className="text-sm font-medium">
                          <span className="text-muted-foreground mr-1">{r.id}</span> {r.text}
                          {r.importance !== "required" && <span className="ml-2 text-xs text-muted-foreground">({r.importance})</span>}
                        </p>
                        <Badge variant="secondary" className={`${t.cls} shrink-0`}>
                          <t.Icon className="h-3 w-3 mr-1" /> {t.label}
                        </Badge>
                      </div>
                      {r.quote && (
                        <p className="mt-1 text-xs italic text-gray-600">
                          “{r.quote}” <span className="not-italic text-muted-foreground">{r.excerpt} · {r.section}</span>
                        </p>
                      )}
                      {r.echo?.length > 0 && (
                        <p className="mt-1 text-xs text-amber-800">
                          This line repeats the job ad&apos;s wording (&ldquo;{r.echo[0]}&rdquo;). Expect the recruiter to ask
                          for a concrete example, so keep only what you can back up.
                        </p>
                      )}
                      {r.status !== "demonstrated" && (
                        <p className="mt-1 text-xs text-gray-700">
                          {improve.has(r.id) && <span className="font-semibold text-amber-700">Improve first · </span>}
                          {r.tip}
                        </p>
                      )}
                    </div>
                  )
                })}
              </div>
              <p className="text-xs text-muted-foreground">{d.note}</p>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </>
  )
}
