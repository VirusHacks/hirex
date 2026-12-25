"use client"

import { useState, useRef, useEffect } from "react"
import { useRouter } from "next/navigation"
import axios from "axios"
import { toast } from "react-hot-toast"
import { X, Paperclip, CheckCircle, Upload, Info } from "lucide-react"
import Image from "next/image"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Alert, AlertDescription } from "@/components/ui/alert"
import LoadingSpinner from "@/components/ui/LoadingSpinner"

// Résumé parsing and AI analysis happen server-side (HireX AI service). The browser only uploads the file.

export default function ApplicationModal({ job, userProfile, onClose }) {
  const router = useRouter()
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)
  const [errorDetails, setErrorDetails] = useState(null)
  const [formData, setFormData] = useState({
    fullName: userProfile?.name || "",
    email: userProfile?.email || "",
    phone: userProfile?.phone || userProfile?.phoneNumber || "",
    resume: userProfile?.resume || null,
  })
  const [errors, setErrors] = useState({})
  const [resumeFile, setResumeFile] = useState(null)
  const [consent, setConsent] = useState(false)
  const fileInputRef = useRef(null)
  const modalRef = useRef(null)

  // Close modal when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (modalRef.current && !modalRef.current.contains(event.target)) {
        onClose()
      }
    }

    document.addEventListener("mousedown", handleClickOutside)
    return () => {
      document.removeEventListener("mousedown", handleClickOutside)
    }
  }, [onClose])

  // Prevent body scrolling when modal is open
  useEffect(() => {
    document.body.style.overflow = "hidden"
    return () => {
      document.body.style.overflow = "auto"
    }
  }, [])

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }))

    // Clear error when user types
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: null }))
    }
  }

  const handleFileChange = (e) => {
    const file = e.target.files[0]
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        setErrors((prev) => ({ ...prev, resume: "File size should be less than 5MB" }))
        return
      }

      if (
        ![
          "application/pdf",
          "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ].includes(file.type)
      ) {
        setErrors((prev) => ({ ...prev, resume: "Please upload a PDF or DOCX document" }))
        return
      }

      setResumeFile(file)
      setErrors((prev) => ({ ...prev, resume: null }))
    }
  }

  const validateForm = () => {
    const newErrors = {}

    if (!formData.fullName.trim()) newErrors.fullName = "Full name is required"
    if (!formData.email.trim()) newErrors.email = "Email is required"
    else if (!/\S+@\S+\.\S+/.test(formData.email)) newErrors.email = "Email is invalid"
    if (!formData.phone.trim()) newErrors.phone = "Phone number is required"
    if (!resumeFile && !formData.resume) newErrors.resume = "Resume is required"

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErrorDetails(null)
    if (!validateForm()) return
    if (!resumeFile) {
      setErrors((prev) => ({ ...prev, resume: "Please attach your résumé" }))
      return
    }
    setLoading(true)
    try {
      const formDataToSend = new FormData()
      formDataToSend.append("resume", resumeFile)
      formDataToSend.append(
        "applicationData",
        JSON.stringify({ fullName: formData.fullName, email: formData.email, phone: formData.phone }),
      )
      // The server parses the résumé, stores the application and queues the evidence analysis.
      const response = await axios.post(`/api/jobs/${job._id}/applications`, formDataToSend, { timeout: 90000 })
      setSuccess(true)
      toast.success("Application submitted successfully!")
      if (response.data?.resume?.report?.warnings?.length) {
        toast(response.data.resume.report.warnings[0], { icon: "ℹ️" })
      }
    } catch (error) {
      const errorMessage =
        error.response?.data?.error || error.response?.data?.message || error.message || "Failed to submit application"
      setErrorDetails({ message: errorMessage, status: error.response?.status, data: null, stack: null })
      toast.error(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  // Determine company name and logo
  const companyName = job.company?.name || "Company"
  const companyLogo = job.company?.logo || null

  return (
    <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4 overflow-y-auto">
      <div ref={modalRef} className="bg-background rounded-lg shadow-lg w-full max-w-md max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="px-6 py-4 border-b sticky top-0 bg-background z-10 flex justify-between items-center">
          <h2 className="text-xl font-bold">{success ? "Application Submitted" : `Apply for ${job.title}`}</h2>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close">
            <X className="h-5 w-5" />
          </Button>
        </div>

        {/* Success state */}
        {success ? (
          <div className="p-6 text-center">
            <div className="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-green-100 mb-4">
              <CheckCircle className="h-8 w-8 text-green-600" />
            </div>
            <h3 className="text-lg font-medium mb-2">Application Submitted!</h3>
            <p className="text-muted-foreground mb-6">
              Your application for <span className="font-medium">{job.title}</span> at{" "}
              <span className="font-medium">{companyName}</span> has been submitted successfully.
            </p>
            <p className="text-muted-foreground mb-6">
              You can track the status of your application in your dashboard.
            </p>
            <Button
              onClick={() => {
                router.push("/dashboard/applications")
                onClose()
              }}
            >
              Go to My Applications
            </Button>
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            {/* Error details for debugging */}
            {errorDetails && (
              <Alert variant="destructive" className="m-4">
                <div className="flex items-start">
                  <Info className="h-5 w-5 mr-2 mt-0.5" />
                  <div>
                    <h4 className="font-medium mb-2">Error Details</h4>
                    <p className="mb-2">Message: {errorDetails.message}</p>
                    <p className="mb-2">Status: {errorDetails.status}</p>
                    {errorDetails.data && (
                      <pre className="text-xs bg-muted p-2 rounded overflow-auto max-h-40">
                        {JSON.stringify(errorDetails.data, null, 2)}
                      </pre>
                    )}
                  </div>
                </div>
              </Alert>
            )}

            {/* Job summary */}
            <div className="px-6 py-4 bg-muted/50">
              <div className="flex items-center">
                <div className="flex-shrink-0 mr-4">
                  <div className="w-12 h-12 bg-background rounded-md overflow-hidden flex items-center justify-center border">
                    {companyLogo ? (
                      <Image
                        src={companyLogo || "/placeholder.svg"}
                        alt={`${companyName} logo`}
                        width={48}
                        height={48}
                        className="object-contain"
                      />
                    ) : (
                      <div className="w-8 h-8 bg-muted rounded-full" />
                    )}
                  </div>
                </div>
                <div>
                  <h3 className="text-lg font-medium">{job.title}</h3>
                  <p className="text-sm text-muted-foreground">
                    {companyName} • {job.location}
                  </p>
                </div>
              </div>
            </div>

            <div className="p-6 space-y-6">
              <div className="space-y-4">
                <div className="grid gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="fullName">
                      Full Name <span className="text-destructive">*</span>
                    </Label>
                    <Input
                      id="fullName"
                      name="fullName"
                      value={formData.fullName}
                      onChange={handleChange}
                      className={errors.fullName ? "border-destructive" : ""}
                    />
                    {errors.fullName && <p className="text-sm text-destructive">{errors.fullName}</p>}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="email">
                      Email <span className="text-destructive">*</span>
                    </Label>
                    <Input
                      type="email"
                      id="email"
                      name="email"
                      value={formData.email}
                      onChange={handleChange}
                      className={errors.email ? "border-destructive" : ""}
                    />
                    {errors.email && <p className="text-sm text-destructive">{errors.email}</p>}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="phone">
                      Phone Number <span className="text-destructive">*</span>
                    </Label>
                    <Input
                      type="tel"
                      id="phone"
                      name="phone"
                      value={formData.phone}
                      onChange={handleChange}
                      className={errors.phone ? "border-destructive" : ""}
                    />
                    {errors.phone && <p className="text-sm text-destructive">{errors.phone}</p>}
                  </div>

                  <div className="space-y-2">
                    <Label>
                      Resume <span className="text-destructive">*</span>
                    </Label>
                    <div className="border-2 border-dashed rounded-md p-6 flex flex-col items-center justify-center">
                      <Upload className="h-10 w-10 text-muted-foreground mb-2" />
                      <div className="flex flex-col items-center text-center">
                        <Label
                          htmlFor="resume-upload"
                          className="text-primary hover:text-primary/90 cursor-pointer font-medium"
                        >
                          Click to upload
                        </Label>
                        <Input
                          id="resume-upload"
                          name="resume-upload"
                          type="file"
                          className="sr-only"
                          ref={fileInputRef}
                          onChange={handleFileChange}
                          accept=".pdf,.doc,.docx"
                        />
                        <p className="text-sm text-muted-foreground mt-1">or drag and drop</p>
                        <p className="text-xs text-muted-foreground mt-1">PDF or Word up to 5MB</p>
                      </div>
                    </div>
                    {resumeFile && (
                      <div className="flex items-center text-sm text-muted-foreground mt-2">
                        <Paperclip className="h-4 w-4 mr-1.5" />
                        <span>{resumeFile.name}</span>
                      </div>
                    )}
                    {formData.resume && !resumeFile && (
                      <div className="flex items-center text-sm text-muted-foreground mt-2">
                        <Paperclip className="h-4 w-4 mr-1.5" />
                        <span>Current resume: {formData.resume.filename}</span>
                      </div>
                    )}
                    {errors.resume && <p className="text-sm text-destructive">{errors.resume}</p>}
                  </div>
                </div>
              </div>

              {/* {resumeFile && resumeFile.type === "application/pdf" && (
                <div className="mt-4 space-y-2">
                  <Label>Extracted Resume Content</Label>
                  <div className="border rounded-md p-3 bg-muted/30 max-h-60 overflow-y-auto">
                    {loading ? (
                      <div className="flex items-center justify-center py-4">
                        <LoadingSpinner className="mr-2" />
                        <span className="text-sm text-muted-foreground">Extracting text...</span>
                      </div>
                    ) : extractedResumeText ? (
                      <pre className="text-xs whitespace-pre-wrap">{extractedResumeText}</pre>
                    ) : (
                      <p className="text-sm text-muted-foreground italic">No text extracted</p>
                    )}
                  </div>
                </div>
              )} */}

              <Alert className="bg-primary/10 border-primary/20">
                <AlertDescription>
                  <label className="flex items-start gap-2 text-sm cursor-pointer">
                    <input
                      type="checkbox"
                      className="mt-1"
                      checked={consent}
                      onChange={(e) => setConsent(e.target.checked)}
                      data-testid="consent-checkbox"
                    />
                    <span>
                      I agree that HireX analyses my résumé against this job, including with an AI model (Google Gemini)
                      that sees résumé excerpts without my contact details. This company&apos;s recruiters see the analysis;
                      people make the decisions. I can withdraw at any time.{" "}
                      <a href="/privacy" target="_blank" rel="noopener noreferrer" className="underline">
                        Privacy & data use
                      </a>
                    </span>
                  </label>
                </AlertDescription>
              </Alert>
            </div>

            {/* Submit button */}
            <div className="px-6 py-4 bg-muted/30 border-t flex justify-end">
              <Button type="submit" disabled={loading || !consent}>
                {loading ? (
                  <>
                    <LoadingSpinner className="mr-2" />
                    Loading...
                  </>
                ) : (
                  "Submit Application"
                )}
              </Button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}

