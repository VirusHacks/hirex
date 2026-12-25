"use client"

import Image from "next/image"
import Link from "next/link"
import { motion } from "framer-motion"
import { ArrowDown, Sparkles, CheckCircle, BrainCircuit } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"

export default function Hero() {
  return (
    <section className="relative min-h-[calc(100vh-4rem)] flex items-center overflow-hidden">
      {/* Background Elements */}
      <div className="absolute inset-0 -z-10 overflow-hidden">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/10 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob"></div>
        <div className="absolute top-1/3 right-1/4 w-96 h-96 bg-secondary/20 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob animation-delay-2000"></div>
        <div className="absolute bottom-1/4 right-1/3 w-96 h-96 bg-muted rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-blob animation-delay-4000"></div>
      </div>

      <div className="container mx-auto px-4 z-10">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          {/* Left Content */}
          <div>
            <motion.div
              className="mb-6"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
            >
              <Badge variant="outline" className="gap-1 px-4 py-1.5 text-sm">
                <Sparkles className="h-3.5 w-3.5" />
                <span>Evidence-based hiring intelligence</span>
              </Badge>
            </motion.div>

            <motion.h1
              className="text-4xl lg:text-5xl font-bold mb-6 tracking-tight"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1 }}
            >
              See why a candidate fits, with the evidence
            </motion.h1>

            <motion.p
              className="text-muted-foreground text-lg mb-8"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.2 }}
            >
              HireX checks every job requirement against the résumé, quotes the lines that prove it, and flags what still
              needs verifying. Candidates get roles that match their real experience; recruiters get explanations
              instead of a black-box score.
            </motion.p>

            <motion.div
              className="flex flex-col sm:flex-row gap-4"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.3 }}
            >
              <Button size="lg" className="rounded-full px-8" asChild>
                <Link href="/signup">Upload your résumé</Link>
              </Button>
              <Button size="lg" variant="outline" className="rounded-full px-8" asChild>
                <Link href="/jobs">Explore jobs</Link>
              </Button>
            </motion.div>

            <motion.div
              className="mt-12 space-y-3"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.4 }}
            >
              <div className="flex items-center gap-2 text-muted-foreground">
                <CheckCircle className="h-5 w-5 text-primary" />
                <span>Every finding quotes the résumé line it relies on</span>
              </div>
              <div className="flex items-center gap-2 text-muted-foreground">
                <CheckCircle className="h-5 w-5 text-primary" />
                <span>Skills listed without project evidence are marked “listed only”</span>
              </div>
              <div className="flex items-center gap-2 text-muted-foreground">
                <CheckCircle className="h-5 w-5 text-primary" />
                <span>Recruiters decide. HireX never auto-rejects anyone</span>
              </div>
            </motion.div>

            <motion.div
              className="mt-12 flex items-center text-muted-foreground"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.5 }}
            >
              <a href="#how-it-works" className="flex items-center hover:text-foreground transition-colors">
                <ArrowDown className="animate-bounce mr-2" />
                <span>Discover how it works</span>
              </a>
            </motion.div>
          </div>

          {/* Right Content - Image and Floating Cards */}
          <motion.div
            className="relative"
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, delay: 0.2 }}
          >
            <div className="relative h-[560px] rounded-2xl overflow-hidden border shadow-xl bg-card">
              <Image
                src="/hero-product.png"
                alt="HireX evidence view: each job requirement with the quoted résumé line that supports it"
                fill
                className="object-cover object-left-top"
                priority
              />
            </div>

            {/* AI Matching Score Card */}
            <motion.div
              className="absolute -top-6 -left-8 bg-card p-4 rounded-xl shadow-md border"
              animate={{
                y: [0, 10, 0],
              }}
              transition={{
                duration: 4,
                repeat: Number.POSITIVE_INFINITY,
                ease: "easeInOut",
              }}
            >
              <div className="flex items-center gap-3">
                <div className="bg-primary p-2 rounded-lg">
                  <BrainCircuit className="h-6 w-6 text-primary-foreground" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <p className="font-semibold">Requirements evidenced</p>
                    <Badge variant="secondary" className="text-xs">
                      5 / 7
                    </Badge>
                  </div>
                  <p className="text-sm text-muted-foreground">Backend Engineer · Payments</p>
                </div>
              </div>
            </motion.div>

            {/* Job Recommendation Card */}
            <motion.div
              className="absolute -bottom-8 -right-6 bg-card p-4 rounded-xl shadow-md border max-w-xs"
              animate={{
                y: [0, -10, 0],
              }}
              transition={{
                duration: 4,
                repeat: Number.POSITIVE_INFINITY,
                ease: "easeInOut",
                delay: 1,
              }}
            >
              <div className="flex items-start gap-3">
                <div className="bg-secondary p-2 rounded-lg mt-1">
                  <Sparkles className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className="font-semibold">Demonstrated</p>
                  <p className="text-sm text-muted-foreground mt-1">
                    “Prevent duplicate payments” ↔ “Implemented idempotent checkout retries…”
                  </p>
                  <div className="mt-2 flex items-center gap-2">
                    <Badge variant="outline" className="text-xs">
                      Quote verified
                    </Badge>
                    <Badge variant="outline" className="text-xs">
                      E5 · experience
                    </Badge>
                  </div>
                </div>
              </div>
            </motion.div>

            {/* Skills Match Card */}
            <motion.div
              className="absolute bottom-24 -left-10 bg-card p-3 rounded-xl shadow-md border"
              animate={{
                x: [0, 10, 0],
              }}
              transition={{
                duration: 5,
                repeat: Number.POSITIVE_INFINITY,
                ease: "easeInOut",
                delay: 2,
              }}
            >
              <div className="flex items-center gap-2">
                <div className="bg-secondary p-1.5 rounded-lg">
                  <CheckCircle className="h-4 w-4 text-primary" />
                </div>
                <div>
                  <p className="font-medium text-sm">Listed only</p>
                  <div className="flex gap-1 mt-1">
                    <Badge variant="secondary" className="text-xs">
                      Kubernetes
                    </Badge>
                    <Badge variant="secondary" className="text-xs">
                      Ask in interview
                    </Badge>
                  </div>
                </div>
              </div>
            </motion.div>
          </motion.div>
        </div>
      </div>
    </section>
  )
}

