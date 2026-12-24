"use client"

import Link from "next/link"
import { motion } from "framer-motion"
import { CheckCircle, Star, Award, Cpu, BarChart3 } from "lucide-react"
import Image from "next/image"
import { Progress } from "@/components/ui/progress"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"

export default function SmartProfile() {
  return (
    <section id="job-seekers" className="py-20">
      <div className="container mx-auto px-4">
        <div className="grid lg:grid-cols-2 gap-16 items-center">
          {/* Left Side - Interactive Profile */}
          <motion.div
            className="relative"
            initial={{ opacity: 0, scale: 0.95 }}
            whileInView={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5 }}
            viewport={{ once: true }}
          >
            <div className="relative w-full h-[600px] mx-auto">
              {/* Background Circle */}
              <div className="absolute inset-0 bg-muted/50 rounded-full" />

              {/* AI Analysis Card */}
              <motion.div
                className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-card p-8 rounded-xl shadow-md border w-[400px]"
                initial={{ y: 20, opacity: 0 }}
                whileInView={{ y: 0, opacity: 1 }}
                transition={{ delay: 0.2 }}
                viewport={{ once: true }}
              >
                <div className="flex items-start gap-6 mb-6">
                  {/* AI Icon */}
                  <div className="bg-primary p-3 rounded-xl">
                    <Cpu className="h-6 w-6 text-primary-foreground" />
                  </div>

                  {/* Profile Info */}
                  <div className="flex-1">
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-3">
                        <Image
                          src="/placeholder.svg?height=48&width=48"
                          alt="Fictional candidate"
                          width={48}
                          height={48}
                          className="rounded-full"
                        />
                        <div>
                          <h3 className="font-medium text-[15px]">Fatima Khan (fictional)</h3>
                          <p className="text-sm text-muted-foreground">Frontend Engineer · résumé parsed</p>
                          <div className="flex items-center gap-1 mt-1">
                            <Badge variant="secondary" className="text-xs">
                              11 excerpts · 5 sections found
                            </Badge>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Skills Analysis */}
                <div className="mb-6 space-y-3">
                  <h4 className="text-sm font-medium mb-2">Evidence for the Frontend Engineer role</h4>

                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-xs text-muted-foreground">React development</span>
                      <span className="text-xs font-medium text-green-700">Demonstrated</span>
                    </div>
                    <Progress value={100} className="h-1.5" />
                  </div>

                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-xs text-muted-foreground">Web performance optimisation</span>
                      <span className="text-xs font-medium text-green-700">Demonstrated</span>
                    </div>
                    <Progress value={100} className="h-1.5" />
                  </div>

                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-xs text-muted-foreground">Accessibility (WCAG)</span>
                      <span className="text-xs font-medium text-green-700">Demonstrated</span>
                    </div>
                    <Progress value={100} className="h-1.5" />
                  </div>
                </div>

                {/* Match Insights */}
                <div className="bg-muted p-4 rounded-lg">
                  <div className="flex items-start gap-3">
                    <BarChart3 className="h-5 w-5 text-primary mt-0.5" />
                    <div>
                      <h4 className="text-sm font-medium">Why it matched</h4>
                      <p className="text-xs text-muted-foreground mt-1">
                        “Improved Largest Contentful Paint from 4.1s to 1.9s on mid-range Android phones over 3G”
                        is the quoted evidence for web performance.
                      </p>
                    </div>
                  </div>
                </div>
              </motion.div>

              {/* Match Score Card */}
              <motion.div
                className="absolute top-20 right-20 bg-card p-4 rounded-xl shadow-md border"
                initial={{ scale: 0 }}
                whileInView={{ scale: 1 }}
                transition={{ delay: 0.4 }}
                viewport={{ once: true }}
              >
                <div className="flex items-center gap-3">
                  <div className="relative w-12 h-12">
                    <svg className="w-full h-full" viewBox="0 0 100 100">
                      <circle cx="50" cy="50" r="45" fill="none" stroke="var(--muted)" strokeWidth="10" />
                      <circle
                        cx="50"
                        cy="50"
                        r="45"
                        fill="none"
                        stroke="var(--primary)"
                        strokeWidth="10"
                        strokeDasharray={`${(5 / 7) * 100 * 2.83} ${100 * 2.83}`}
                        strokeLinecap="round"
                        transform="rotate(-90 50 50)"
                      />
                    </svg>
                    <div className="absolute inset-0 flex items-center justify-center">
                      <span className="text-sm font-bold">5/7</span>
                    </div>
                  </div>
                  <div>
                    <p className="text-sm font-medium">Requirements evidenced</p>
                    <p className="text-xs text-muted-foreground">Frontend Engineer (demo)</p>
                  </div>
                </div>
              </motion.div>

              {/* Skills Badge */}
              <motion.div
                className="absolute bottom-32 left-20 bg-card p-3 rounded-xl shadow-md border"
                initial={{ scale: 0 }}
                whileInView={{ scale: 1 }}
                transition={{ delay: 0.6 }}
                viewport={{ once: true }}
              >
                <div className="flex items-center gap-2">
                  <Award className="h-5 w-5 text-primary" />
                  <div>
                    <p className="text-sm font-medium">Quote-verified evidence</p>
                    <div className="flex gap-1 mt-1">
                      <Badge variant="secondary" className="text-xs">
                        React
                      </Badge>
                      <Badge variant="secondary" className="text-xs">
                        TypeScript
                      </Badge>
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>
          </motion.div>

          {/* Right Side - Content */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            whileInView={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.5 }}
            viewport={{ once: true }}
            className="max-w-lg"
          >
            <Badge variant="outline" className="mb-6 gap-1 px-4 py-1.5">
              <Star className="h-3.5 w-3.5" />
              <span>Your résumé, understood</span>
            </Badge>

            <h2 className="text-4xl font-bold leading-tight mb-6">Your experience counts, not just your keywords</h2>

            <p className="text-muted-foreground text-lg leading-relaxed mb-8">
              HireX reads your résumé as evidence. A project that shows a skill counts for more than a skill in a list,
              and different wording for the same work still matches. You see why a role was recommended and which of
              its requirements your résumé does not show yet.
            </p>

            <div className="space-y-4 mb-8">
              <div className="flex gap-3">
                <div className="bg-secondary p-2 rounded-lg h-min mt-1">
                  <CheckCircle className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <h3 className="font-medium text-lg">Evidence over keywords</h3>
                  <p className="text-muted-foreground">
                    Requirements are matched to the bullets where you actually did the work.
                  </p>
                </div>
              </div>

              <div className="flex gap-3">
                <div className="bg-secondary p-2 rounded-lg h-min mt-1">
                  <CheckCircle className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <h3 className="font-medium text-lg">Meaning, not exact words</h3>
                  <p className="text-muted-foreground">
                    Semantic matching links “idempotent retries” to “preventing duplicate payments”.
                  </p>
                </div>
              </div>

              <div className="flex gap-3">
                <div className="bg-secondary p-2 rounded-lg h-min mt-1">
                  <CheckCircle className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <h3 className="font-medium text-lg">Transparent recommendations</h3>
                  <p className="text-muted-foreground">
                    Each recommended role shows the closest matching lines and the least-evidenced requirements.
                  </p>
                </div>
              </div>
            </div>

            <Button className="rounded-full px-8" asChild>
              <Link href="/signup">Upload your résumé</Link>
            </Button>
          </motion.div>
        </div>
      </div>
    </section>
  )
}

