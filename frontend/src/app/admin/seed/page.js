export default function SeedPage() {
  return (
    <div className="container max-w-2xl mx-auto py-16">
      <h1 className="text-2xl font-bold mb-4">Demo data</h1>
      <p className="text-muted-foreground mb-4">
        Seeding is no longer triggered from the browser: the old button wiped the database. Run the reproducible,
        fictional demo seed from the backend instead (local databases only):
      </p>
      <pre className="bg-muted rounded p-4 text-sm overflow-x-auto">cd backend && .venv/bin/python -m demo.seed --reset</pre>
      <p className="text-muted-foreground mt-4 text-sm">See docs/restoration/DEMO_SETUP.md for accounts and scenarios.</p>
    </div>
  )
}
