"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { useSession } from "next-auth/react"
import { Briefcase, Loader2, BarChart3, Users } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"

// All jobs across the companies the signed-in recruiter manages.
export default function AllJobsPage() {
  const { data: session, status } = useSession()
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (status !== "authenticated") return
    ;(async () => {
      try {
        const res = await fetch(`/api/companies?userId=${session.user.id}`)
        const { companies = [] } = await res.json()
        const all = []
        for (const c of companies) {
          const jobs = await (await fetch(`/api/jobs?companyId=${c._id}&limit=200`)).json()
          for (const j of jobs.jobs || []) all.push({ ...j, companyName: c.name, companyId: c._id })
        }
        setRows(all)
      } catch {
        setError("Could not load jobs")
      } finally {
        setLoading(false)
      }
    })()
  }, [status, session])

  return (
    <div className="container py-8 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">All jobs</h1>
          <p className="text-muted-foreground">Every role across the companies you manage</p>
        </div>
        <Button asChild>
          <Link href="/admin/companies">Post a job</Link>
        </Button>
      </div>
      {loading && <Loader2 className="h-6 w-6 animate-spin text-primary" />}
      {error && <p className="text-sm text-red-600">{error}</p>}
      {!loading && !rows.length && !error && (
        <p className="text-muted-foreground">No jobs yet. Register a company and post your first role.</p>
      )}
      <div className="space-y-3">
        {rows.map((j) => (
          <Card key={j._id}>
            <CardContent className="p-5 flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Briefcase className="h-4 w-4 text-primary" />
                  <span className="font-medium">{j.title}</span>
                  {j.isActive === false && <Badge variant="outline">Closed</Badge>}
                </div>
                <p className="text-sm text-muted-foreground mt-1">
                  {j.companyName} · {j.location} · {j.experienceLevel}
                </p>
              </div>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" asChild>
                  <Link href={`/admin/companies/${j.companyId}/jobs/${j._id}/applications`}>
                    <Users className="h-4 w-4 mr-2" /> Applicants
                  </Link>
                </Button>
                <Button variant="outline" size="sm" asChild>
                  <Link href={`/admin/companies/${j.companyId}/jobs/${j._id}/analytics`}>
                    <BarChart3 className="h-4 w-4 mr-2" /> Analytics
                  </Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
