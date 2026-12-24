"use client"

import { useState, useRef, useEffect } from "react"
import { Bot, User, Send, Loader2, AlertCircle, Info } from 'lucide-react'
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Textarea } from "@/components/ui/textarea"
import { Badge } from "@/components/ui/badge"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { cn } from "@/lib/utils"

const WELCOME = {
  id: "welcome",
  role: "assistant",
  content:
    "Hello! I explain the evidence behind each candidate's analysis for this job. Answers cite résumé excerpts (e.g. A1:E7) and I'll say when information is missing. Hiring decisions stay with you.",
}

// Minimal, safe rendering: **bold** and line breaks (no HTML injection).
function renderContent(text) {
  return String(text)
    .split("\n")
    .map((line, i) => (
      <p key={i} className={line.trim() ? "" : "h-2"}>
        {line.split(/(\*\*[^*]+\*\*)/g).map((part, j) =>
          part.startsWith("**") && part.endsWith("**") ? <strong key={j}>{part.slice(2, -2)}</strong> : part,
        )}
      </p>
    ))
}

export function AIExplainabilityAgent({ jobId, applicationId, compareApplicationId, className }) {
  const [isExpanded, setIsExpanded] = useState(false)
  const messagesEndRef = useRef(null)
  const [messages, setMessages] = useState([WELCOME])
  const [input, setInput] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)

  const handleInputChange = (e) => setInput(e.target.value)

  const handleSubmit = async (e) => {
    e?.preventDefault?.()
    const text = input.trim()
    if (!text || isLoading) return
    const next = [...messages, { id: crypto.randomUUID(), role: "user", content: text }]
    setMessages(next)
    setInput("")
    setIsLoading(true)
    setError(null)
    try {
      const res = await fetch("/api/ai/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          jobId,
          applicationId,
          compareApplicationId,
          messages: next.filter((m) => m.id !== "welcome").map(({ role, content }) => ({ role, content })),
        }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || "The assistant is unavailable")
      setMessages((m) => [
        ...m,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: data.content,
          citations: data.citations || [],
          insufficient: data.insufficient_information,
          candidates: data.candidates || [],
        },
      ])
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }

  // Scroll to bottom of chat when new messages arrive
  useEffect(() => {
    const scrollToBottom = () => {
      if (messagesEndRef.current) {
        messagesEndRef.current.scrollIntoView({ behavior: "smooth" })
      }
    }
    scrollToBottom()
  }, [messages])

  // Example queries to help users get started
  const exampleQueries = applicationId
    ? [
        "Which requirements are supported by this résumé?",
        "Which skills are listed without project evidence?",
        "What should I clarify in the interview?",
        "How was the evidence score calculated?",
      ]
    : [
        "Which candidates show direct evidence for the must-have requirements?",
        "Why might one candidate appear more relevant than another?",
        "Generate technical interview questions for this role",
        "Explain the scoring system",
      ]

  const handleExampleClick = (query) => {
    setInput(query)
  }

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  return (
    <Card className={cn("border shadow-md", className, isExpanded ? "fixed inset-4 z-50 flex flex-col" : "")}>
      <CardHeader className="bg-muted/50 pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Avatar className="h-8 w-8 bg-primary/10">
              <AvatarFallback className="text-primary">
                <Bot size={16} />
              </AvatarFallback>
            </Avatar>
            <div>
              <CardTitle className="text-base">AI Recruitment Assistant</CardTitle>
              <CardDescription className="text-xs">
                Ask questions about candidates and selection decisions
              </CardDescription>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button variant="ghost" size="icon" onClick={() => setIsExpanded(!isExpanded)}>
                    {isExpanded ? (
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <polyline points="4 14 10 14 10 20"></polyline>
                        <polyline points="20 10 14 10 14 4"></polyline>
                        <line x1="14" y1="10" x2="21" y2="3"></line>
                        <line x1="3" y1="21" x2="10" y2="14"></line>
                      </svg>
                    ) : (
                      <svg
                        xmlns="http://www.w3.org/2000/svg"
                        width="16"
                        height="16"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <polyline points="15 3 21 3 21 9"></polyline>
                        <polyline points="9 21 3 21 3 15"></polyline>
                        <line x1="21" y1="3" x2="14" y2="10"></line>
                        <line x1="3" y1="21" x2="10" y2="14"></line>
                      </svg>
                    )}
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  <p>{isExpanded ? "Minimize" : "Expand"}</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button variant="ghost" size="icon">
                    <Info size={16} />
                  </Button>
                </TooltipTrigger>
                <TooltipContent className="max-w-[300px]">
                  <p>
                    Answers are grounded in this job's requirements, the stored evidence analysis and résumé excerpts.
                    Citations like A1:E7 point to excerpt E7 of candidate A1. It does not make hiring decisions.
                  </p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </div>
        </div>
      </CardHeader>
      <CardContent className={cn("p-0 overflow-hidden", isExpanded ? "flex-1" : "h-[320px]")}>
        <div className="h-full overflow-y-auto p-4 space-y-4">
          {messages.map((message) => (
            <div
              key={message.id}
              className={cn("flex items-start gap-3 text-sm", message.role === "user" ? "justify-end" : "")}
            >
              {message.role === "assistant" && (
                <Avatar className="h-8 w-8 mt-0.5 bg-primary/10">
                  <AvatarFallback className="text-primary">
                    <Bot size={16} />
                  </AvatarFallback>
                </Avatar>
              )}
              <div
                className={cn(
                  "rounded-lg px-3 py-2 max-w-[80%]",
                  message.role === "user" ? "bg-primary text-primary-foreground" : "bg-muted",
                )}
              >
                <div className="space-y-1">{renderContent(message.content)}</div>
                {message.role === "assistant" && message.citations?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {message.citations.map((c) => (
                      <Badge key={c} variant="outline" className="text-[10px] font-mono">
                        {c}
                      </Badge>
                    ))}
                  </div>
                )}
                {message.role === "assistant" && message.candidates?.length > 0 && (
                  <div className="mt-1 text-[10px] text-muted-foreground">
                    {message.candidates.map((c) => `${c.tag} = ${c.name}`).join(" · ")}
                  </div>
                )}
              </div>
              {message.role === "user" && (
                <Avatar className="h-8 w-8 mt-0.5 bg-muted">
                  <AvatarFallback>
                    <User size={16} />
                  </AvatarFallback>
                </Avatar>
              )}
            </div>
          ))}
          {isLoading && (
            <div className="flex items-start gap-3 text-sm">
              <Avatar className="h-8 w-8 mt-0.5 bg-primary/10">
                <AvatarFallback className="text-primary">
                  <Bot size={16} />
                </AvatarFallback>
              </Avatar>
              <div className="rounded-lg px-3 py-2 bg-muted flex items-center gap-2">
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Thinking...</span>
              </div>
            </div>
          )}
          {error && (
            <div className="flex items-start gap-3 text-sm">
              <Avatar className="h-8 w-8 mt-0.5 bg-destructive/10">
                <AvatarFallback className="text-destructive">
                  <AlertCircle size={16} />
                </AvatarFallback>
              </Avatar>
              <div className="rounded-lg px-3 py-2 bg-destructive/10 text-destructive">{error}</div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </CardContent>
      <CardFooter className="border-t p-3 bg-muted/30">
        {messages.length === 1 && (
          <div className="w-full mb-3 flex flex-wrap gap-2">
            {exampleQueries.map((query, index) => (
              <Badge
                key={index}
                variant="outline"
                className="cursor-pointer hover:bg-muted"
                onClick={() => handleExampleClick(query)}
              >
                {query}
              </Badge>
            ))}
          </div>
        )}
        <form onSubmit={handleSubmit} className="w-full flex gap-2">
          <Textarea
            placeholder="Ask about candidates or selection decisions..."
            className="min-h-[40px] resize-none"
            value={input}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
          />
          <Button type="submit" size="icon" disabled={isLoading || !input.trim()}>
            <Send size={16} />
            <span className="sr-only">Send message</span>
          </Button>
        </form>
      </CardFooter>
    </Card>
  )
}