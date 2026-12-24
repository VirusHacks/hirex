"use client"

import { useState } from "react"
import Image from "next/image"
import Link from "next/link"
import { formatDistanceToNow } from "date-fns"
import { MapPin, DollarSign, Clock, Share2, Bookmark, BookmarkCheck } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Card } from "@/components/ui/card"

export default function JobCard({ job, onApplyClick }) {
  const [isSaved, setIsSaved] = useState(false)

  const [expanded, setExpanded] = useState(false)
  const currency = job.salaryCurrency === "INR" ? "₹" : job.salaryCurrency === "USD" || !job.salaryCurrency ? "$" : `${job.salaryCurrency} `
  const formatSalary = (min, max) => {
    if (!min && !max) return "Not specified"
    const f = (n) => `${currency}${Number(n).toLocaleString("en-IN")}`
    if (!min) return `Up to ${f(max)}`
    if (!max) return `From ${f(min)}`
    return `${f(min)} - ${f(max)}${job.salaryPeriod ? ` / ${job.salaryPeriod.toLowerCase()}` : ""}`
  }

  const formatPostedTime = (date) => {
    if (!date) return "Recently"
    return formatDistanceToNow(new Date(date), { addSuffix: true })
  }

  const toggleSave = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setIsSaved(!isSaved)
  }

  const handleShare = (e) => {
    e.preventDefault()
    e.stopPropagation()

    if (navigator.share) {
      navigator.share({
        title: `${job.title} at ${job.company?.name || "Company"}`,
        text: `Check out this job: ${job.title} at ${job.company?.name || "Company"}`,
        url: window.location.href,
      })
    } else {
      navigator.clipboard
        .writeText(window.location.href)
        .then(() => alert("Link copied to clipboard!"))
        .catch((err) => console.error("Could not copy link: ", err))
    }
  }

  return (
    <Card className="overflow-hidden hover:shadow-md transition-shadow">
      <div className="p-5">
        <div className="flex items-start">
          {/* Company Logo */}
          <div className="flex-shrink-0 mr-4">
            <div className="w-12 h-12 bg-background rounded-md overflow-hidden flex items-center justify-center border">
              {job.company?.logo ? (
                <Image
                  src={job.company.logo || "/placeholder.svg"}
                  alt={`${job.company.name} logo`}
                  width={48}
                  height={48}
                  className="object-contain"
                />
              ) : (
                <div className="w-12 h-12 bg-muted rounded-md flex items-center justify-center text-muted-foreground">
                  {job.company?.name?.charAt(0) || "C"}
                </div>
              )}
            </div>
          </div>

          {/* Job Info */}
          <div className="flex-1">
            <div className="flex justify-between items-start">
              <div>
                <h3 className="text-lg font-semibold hover:text-primary">{job.title}</h3>
                <p className="text-sm text-muted-foreground">{job.company?.name || "Company"}</p>
              </div>
              <div className="flex space-x-1">
                <Button variant="ghost" size="icon" className="h-8 w-8" onClick={handleShare} aria-label="Share job">
                  <Share2 className="h-4 w-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8"
                  onClick={toggleSave}
                  aria-label={isSaved ? "Unsave job" : "Save job"}
                >
                  {isSaved ? <BookmarkCheck className="h-4 w-4 text-primary" /> : <Bookmark className="h-4 w-4" />}
                </Button>
              </div>
            </div>

            {/* Job Details */}
            <div className="mt-2 space-y-2">
              <div className="flex flex-wrap gap-y-2">
                {job.location && (
                  <div className="flex items-center text-sm text-muted-foreground mr-4">
                    <MapPin className="h-4 w-4 mr-1" />
                    <span>{job.location}</span>
                  </div>
                )}

                {(job.salaryMin || job.salaryMax) && (
                  <div className="flex items-center text-sm text-muted-foreground mr-4">
                    <DollarSign className="h-4 w-4 mr-1" />
                    <span>{formatSalary(job.salaryMin, job.salaryMax)}</span>
                  </div>
                )}

                <div className="flex items-center text-sm text-muted-foreground">
                  <Clock className="h-4 w-4 mr-1" />
                  <span>Posted {formatPostedTime(job.createdAt)}</span>
                </div>
              </div>

              {/* Skills/Tags */}
              {job.skills && job.skills.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-2">
                  {job.skills.slice(0, 5).map((skill) => (
                    <Badge key={skill} variant="secondary" className="text-xs">
                      {skill}
                    </Badge>
                  ))}
                  {job.skills.length > 5 && (
                    <Badge variant="outline" className="text-xs">
                      +{job.skills.length - 5} more
                    </Badge>
                  )}
                </div>
              )}

              {/* Description */}
              <div className="mt-2">
                <p className={`text-sm ${expanded ? "" : "line-clamp-2"}`}>{job.description || "No description provided."}</p>
                {expanded && (
                  <div className="mt-3 grid gap-3 md:grid-cols-2 text-sm">
                    {job.requirements && (
                      <div>
                        <h4 className="font-medium mb-1">Requirements</h4>
                        <p className="whitespace-pre-line text-muted-foreground">{job.requirements}</p>
                      </div>
                    )}
                    {job.responsibilities && (
                      <div>
                        <h4 className="font-medium mb-1">Responsibilities</h4>
                        <p className="whitespace-pre-line text-muted-foreground">{job.responsibilities}</p>
                      </div>
                    )}
                  </div>
                )}
                <div className="mt-1">
                  <Button variant="link" className="h-auto p-0 text-sm" onClick={() => setExpanded((v) => !v)}>
                    {expanded ? "Show less" : "Show more"}
                  </Button>
                </div>
              </div>

              {/* Apply Button */}
              <div className="mt-4">
                <Button onClick={() => onApplyClick(job)}>Learn More & Apply</Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  )
}

