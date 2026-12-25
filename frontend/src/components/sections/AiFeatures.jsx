"use client"

import { motion } from "framer-motion"
import { BrainCircuit, Zap, Target, LineChart, Sparkles, Lightbulb } from "lucide-react"
import { Card, CardContent } from "@/components/ui/card"

export default function AiFeatures() {
  const features = [
    {
      icon: <BrainCircuit className="h-6 w-6" />,
      name: "Evidence-Backed Analysis",
      description: "Each job requirement is judged against the résumé and backed by a verbatim quote, or marked as not evidenced.",
      color: "bg-primary",
    },
    {
      icon: <Target className="h-6 w-6" />,
      name: "Semantic Search, Both Ways",
      description: "Candidates find relevant roles and recruiters find relevant people, even when the wording differs.",
      color: "bg-primary",
    },
    {
      icon: <Zap className="h-6 w-6" />,
      name: "Verified, Not Guessed",
      description: "A verification step removes any claim it cannot trace to the résumé text.",
      color: "bg-primary",
    },
    {
      icon: <LineChart className="h-6 w-6" />,
      name: "Honest Gaps",
      description: "See which requirements your résumé does not yet show, so you know what to strengthen.",
      color: "bg-primary",
    },
    {
      icon: <Sparkles className="h-6 w-6" />,
      name: "Interview-Ready Questions",
      description: "Recruiters get targeted questions for what the résumé leaves unverified.",
      color: "bg-primary",
    },
    {
      icon: <Lightbulb className="h-6 w-6" />,
      name: "Fairness Audited",
      description: "Scoring is tested with IBM AI Fairness 360 and name-swap checks on synthetic data.",
      color: "bg-primary",
    },
  ]

  return (
    <section id="employers" className="py-20 bg-muted/50">
      <div className="container mx-auto px-4">
        <motion.div
          className="text-center max-w-3xl mx-auto mb-16"
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          viewport={{ once: true }}
        >
          <h2 className="text-3xl font-bold mb-4">AI where it helps, rules where it matters</h2>
          <p className="text-muted-foreground text-lg">
            Language models judge evidence and write explanations. Deterministic checks verify every claim, compute the
            scores and keep results reproducible.
          </p>
        </motion.div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map((feature, index) => (
            <motion.div
              key={index}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              viewport={{ once: true }}
            >
              <Card className="h-full overflow-hidden group">
                <CardContent className="p-6">
                  <div className="relative">
                    <div
                      className={`absolute -top-10 -left-10 w-24 h-24 ${feature.color} opacity-10 rounded-full group-hover:scale-150 transition-transform duration-500`}
                    ></div>
                    <div className={`${feature.color} text-primary-foreground rounded-lg p-3 mb-4 relative`}>
                      {feature.icon}
                    </div>
                  </div>
                  <h3 className="text-xl font-semibold mb-2">{feature.name}</h3>
                  <p className="text-muted-foreground">{feature.description}</p>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  )
}

