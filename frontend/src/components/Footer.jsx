import Link from "next/link"

const columns = [
  {
    title: "Product",
    links: [
      { label: "How it works", href: "/#how-it-works" },
      { label: "Browse jobs", href: "/jobs" },
      { label: "Create an account", href: "/signup" },
      { label: "Sign in", href: "/signin" },
    ],
  },
  {
    title: "For candidates",
    links: [
      { label: "Upload your résumé", href: "/dashboard" },
      { label: "Recommended roles", href: "/dashboard" },
      { label: "My applications", href: "/dashboard/applications" },
    ],
  },
  {
    title: "For recruiters",
    links: [
      { label: "Recruiter dashboard", href: "/admin" },
      { label: "Register a company", href: "/admin/register-company" },
      { label: "All jobs", href: "/admin/jobs" },
    ],
  },
  {
    title: "Trust",
    links: [
      { label: "Privacy & data use", href: "/privacy" },
      { label: "Terms", href: "/terms" },
    ],
  },
]

export default function Footer() {
  return (
    <footer className="bg-muted pt-16 pb-8">
      <div className="container mx-auto px-4">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-8 mb-12">
          <div className="lg:col-span-1">
            <Link href="/" className="flex items-center gap-2 mb-4">
              <span className="font-bold text-xl">
                Hire<span className="text-primary">X</span>
              </span>
            </Link>
            <p className="text-muted-foreground">
              Evidence-based hiring intelligence: every finding cites the résumé, and people make the decisions.
            </p>
          </div>
          {columns.map((col) => (
            <div key={col.title}>
              <h3 className="text-lg font-semibold mb-4">{col.title}</h3>
              <ul className="space-y-2">
                {col.links.map((l) => (
                  <li key={l.label}>
                    <Link href={l.href} className="text-muted-foreground hover:text-primary transition-colors">
                      {l.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="text-center text-muted-foreground text-sm pt-6 border-t space-y-1">
          <p>© {new Date().getFullYear()} HireX. Portfolio project.</p>
          <p>The demo uses fictional companies, candidates and résumés.</p>
        </div>
      </div>
    </footer>
  )
}
