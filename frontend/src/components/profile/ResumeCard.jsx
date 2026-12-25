"use client"

import { useEffect, useRef, useState } from "react"
import Link from "next/link"
import { FileText, Upload, Loader2, AlertCircle, CheckCircle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import RecommendedJobs from "@/components/jobs/RecommendedJobs"

// Candidate profile résumé: upload → parsed server-side → structured profile + recommendations.
export default function ResumeCard() {
  const [resume, setResume] = useState(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const [version, setVersion] = useState(0)
  const input = useRef(null)

  useEffect(() => {
    fetch("/api/users/resume")
      .then((r) => r.json())
      .then((d) => setResume(d.resume || null))
      .catch(() => setError("Could not load your résumé"))
      .finally(() => setLoading(false))
  }, [version])

  const upload = async (file) => {
    if (!file) return
    setUploading(true)
    setError(null)
    const fd = new FormData()
    fd.append("resume", file)
    try {
      const r = await fetch("/api/users/resume", { method: "POST", body: fd })
      const d = await r.json()
      if (!r.ok) throw new Error(d.error || "Upload failed")
      setResume(d.resume)
      setVersion((v) => v + 1)
    } catch (e) {
      setError(e.message)
    } finally {
      setUploading(false)
    }
  }

  const profile = resume?.profile
  const skills = profile?.skills?.map((s) => s.name) || resume?.chunks?.filter((c) => c.section === "skills").map((c) => c.text) || []

  return (
    <div className="space-y-6">
      <div className="bg-white p-4 border rounded-lg shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-semibold flex items-center">
            <FileText className="h-4 w-4 mr-2" /> Your Résumé
          </h2>
          <input
            ref={input}
            type="file"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            className="hidden"
            onChange={(e) => upload(e.target.files?.[0])}
            data-testid="resume-input"
          />
          <Button size="sm" onClick={() => input.current?.click()} disabled={uploading}>
            {uploading ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Upload className="h-4 w-4 mr-2" />}
            {resume ? "Replace" : "Upload"} résumé
          </Button>
        </div>
        {loading && <p className="text-sm text-muted-foreground">Loading…</p>}
        {error && (
          <p className="text-sm text-red-600 flex items-center">
            <AlertCircle className="h-4 w-4 mr-2" /> {error}
          </p>
        )}
        {!loading && !resume && !error && (
          <p className="text-sm text-muted-foreground">
            Upload a PDF or DOCX résumé. It is parsed on our server and used to recommend relevant roles.
          </p>
        )}
        {resume && (
          <div className="space-y-3 text-sm">
            <p className="flex items-center text-green-700">
              <CheckCircle className="h-4 w-4 mr-2" /> {resume.filename} parsed · {resume.report?.chunk_count} excerpts ·
              confidence {resume.report?.confidence}
            </p>
            <p className="text-muted-foreground">Sections found: {resume.report?.sections_found?.join(", ")}</p>
            {resume.report?.warnings?.map((w, i) => (
              <p key={i} className="text-amber-700 text-xs">⚠ {w}</p>
            ))}
            {skills.length > 0 && (
              <div className="flex flex-wrap gap-1">
                {skills.slice(0, 20).map((s, i) => (
                  <Badge key={i} variant="secondary" className="font-normal">
                    {s}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
      {resume && <RecommendedJobs key={version} />}
      <div className="flex gap-3">
        <Button asChild variant="outline">
          <Link href="/jobs">Browse all jobs</Link>
        </Button>
        <Button asChild variant="outline">
          <Link href="/dashboard/applications">My applications</Link>
        </Button>
      </div>
    </div>
  )
}
