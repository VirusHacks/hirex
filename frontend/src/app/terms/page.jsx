import Link from "next/link"

export const metadata = { title: "Terms · HireX" }

export default function TermsPage() {
  return (
    <main className="container max-w-3xl mx-auto py-16 px-4">
      <Link href="/" className="text-sm text-muted-foreground">← HireX</Link>
      <h1 className="text-3xl font-bold mt-4 mb-6">Terms</h1>
      <ul className="list-disc pl-6 space-y-2 text-muted-foreground">
        <li>HireX is a portfolio and demonstration project, provided as is, without warranties.</li>
        <li>Upload only résumés you have the right to share. Do not upload other people&apos;s personal data.</li>
        <li>
          Scores measure how much of a job&apos;s stated requirements a résumé shows evidence for. They are not
          predictions of job performance and must not be the sole basis for a hiring decision.
        </li>
        <li>Recruiters remain responsible for their hiring decisions and for complying with applicable law.</li>
        <li>
          See <Link href="/privacy" className="underline">Privacy & data use</Link> for how data and AI are used.
        </li>
      </ul>
    </main>
  )
}
