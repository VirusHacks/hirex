import Link from "next/link"

export const metadata = { title: "Privacy & data use · HireX" }

export default function PrivacyPage() {
  return (
    <main className="container max-w-3xl mx-auto py-16 px-4 prose prose-sm">
      <Link href="/" className="text-sm text-muted-foreground">← HireX</Link>
      <h1 className="text-3xl font-bold mt-4 mb-6">Privacy & data use</h1>
      <p className="text-muted-foreground mb-6">
        HireX is a portfolio project. This page describes exactly what the software does with data. The public demo
        uses fictional people and companies only.
      </p>

      <h2 className="text-xl font-semibold mt-8 mb-2">What we process</h2>
      <ul className="list-disc pl-6 space-y-1 text-muted-foreground">
        <li>Your account details (name, email, phone) and a hashed password.</li>
        <li>Résumés you upload (PDF or DOCX), stored on the HireX server and split into text excerpts.</li>
        <li>For each application: an evidence analysis of your résumé against that job&apos;s requirements.</li>
      </ul>

      <h2 className="text-xl font-semibold mt-8 mb-2">How AI is used</h2>
      <ul className="list-disc pl-6 space-y-1 text-muted-foreground">
        <li>
          Résumé excerpts (without your name, email or phone) and the job&apos;s requirements are sent to a language-model
          provider (Google Gemini) to judge evidence and write explanations.
        </li>
        <li>Embeddings for search are computed locally; they are not sent to third parties.</li>
        <li>
          Analyses are decision support only. HireX never rejects, shortlists or contacts anyone automatically; recruiters
          make every status change, and each change is recorded with who made it and when.
        </li>
        <li>HireX does not use or infer gender, age, religion, caste, nationality or photos when assessing candidates.</li>
      </ul>

      <h2 className="text-xl font-semibold mt-8 mb-2">Who can see what</h2>
      <ul className="list-disc pl-6 space-y-1 text-muted-foreground">
        <li>Only recruiters of the company you applied to can see that application, its résumé and its analysis.</li>
        <li>You can see your own applications and their status. Recruiter notes and analyses stay with the recruiter.</li>
      </ul>

      <h2 className="text-xl font-semibold mt-8 mb-2">Your controls</h2>
      <ul className="list-disc pl-6 space-y-1 text-muted-foreground">
        <li>Replace your résumé on an application at any time; the analysis re-runs.</li>
        <li>
          Withdraw an application from <Link href="/dashboard/applications" className="underline">My applications</Link>.
          This deletes the application, its analysis, its résumé copy and its search index entry.
        </li>
      </ul>
    </main>
  )
}
