"use client"

import { motion } from "framer-motion"
import { Star, Quote } from "lucide-react"
import Link from "next/link"
import { Card, CardContent } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"

export default function SuccessStories() {
  // Real outputs of the HireX pipeline on the fictional demo dataset (backend/demo). Not testimonials.
  const examples = [
    {
      name: "Asha Verma",
      role: "Backend Engineer → Payments role",
      requirement: "Prevent duplicate payments when clients retry",
      status: "Demonstrated",
      statusClass: "bg-green-500/10 text-green-700",
      evidence: "“Implemented idempotent checkout retries using client-generated request keys…”",
      note: "Matched despite different wording: semantic understanding, then quote verification.",
    },
    {
      name: "Rohan Mehta",
      role: "Lists Kafka, Kubernetes, Go… in skills",
      requirement: "Experience with event-driven systems such as Kafka",
      status: "Listed only",
      statusClass: "bg-amber-500/10 text-amber-700",
      evidence: "Appears only in the skills list; projects are a todo app and a weather widget.",
      note: "Keyword stuffing earns little credit without project or work evidence.",
    },
    {
      name: "Kavya Iyer",
      role: "Java payouts engineer → Payments role",
      requirement: "Production observability: metrics, tracing, alerting",
      status: "Not evidenced",
      statusClass: "bg-gray-500/10 text-gray-700",
      evidence: "Nothing in the résumé shows it, which is not the same as lacking it.",
      note: "Becomes a suggested interview question instead of a silent penalty.",
    },
  ]

  return (
    <section id="examples" className="py-20 relative overflow-hidden">
      <div className="absolute inset-0 -z-10 overflow-hidden">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/5 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob"></div>
        <div className="absolute top-1/3 right-1/4 w-96 h-96 bg-secondary/10 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob animation-delay-2000"></div>
      </div>

      <div className="container mx-auto px-4">
        <motion.div
          className="text-center max-w-3xl mx-auto mb-16"
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          viewport={{ once: true }}
        >
          <Badge variant="outline" className="mb-6 gap-1 px-4 py-1.5">
            <Star className="h-3.5 w-3.5" />
            <span>Explainability</span>
          </Badge>

          <h2 className="text-4xl font-bold mb-6">Every finding comes with its evidence</h2>

          <p className="text-muted-foreground text-lg">
            HireX checks each job requirement against the résumé and shows the line it relied on. These are real outputs
            from our fictional demo dataset.
          </p>
        </motion.div>

        <div className="grid md:grid-cols-3 gap-8">
          {examples.map((ex, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              viewport={{ once: true }}
            >
              <Card className="h-full">
                <CardContent className="p-6">
                  <div className="mb-4">
                    <h3 className="font-semibold">{ex.name}</h3>
                    <p className="text-sm text-muted-foreground">{ex.role}</p>
                  </div>
                  <div className="bg-muted p-3 rounded-lg mb-4">
                    <p className="text-xs text-muted-foreground mb-1">Job requirement</p>
                    <p className="text-sm font-medium">{ex.requirement}</p>
                    <span className={`inline-block mt-2 text-xs font-medium px-2 py-0.5 rounded ${ex.statusClass}`}>
                      {ex.status}
                    </span>
                  </div>
                  <div className="mb-4 relative">
                    <Quote className="absolute -top-2 -left-2 h-6 w-6 text-muted" />
                    <p className="text-muted-foreground relative z-10 pl-4 text-sm italic">{ex.evidence}</p>
                  </div>
                  <p className="text-xs text-muted-foreground">{ex.note}</p>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>

        <motion.div
          className="text-center mt-12"
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.3 }}
          viewport={{ once: true }}
        >
          <p className="text-muted-foreground mb-6">
            People and companies shown are fictional. Hiring decisions always stay with recruiters.
          </p>
          <Button className="rounded-full px-8" asChild>
            <Link href="/signup">Try it with your résumé</Link>
          </Button>
        </motion.div>
      </div>
    </section>
  )
}

