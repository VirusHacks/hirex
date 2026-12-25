import { test, expect } from "@playwright/test"
import path from "node:path"
import { SHOTS, collectErrors, loadState, saveState, signIn } from "./helpers.mjs"

async function paymentsUrls(page) {
  const companies = await (await page.request.get("/api/companies?userId=" + (await (await page.request.get("/api/auth/session")).json()).user.id)).json()
  const companyId = companies.companies[0]._id
  const jobs = await (await page.request.get(`/api/jobs?companyId=${companyId}&limit=50`)).json()
  const job = jobs.jobs.find((j) => j.title === "Backend Software Engineer — Payments")
  return { companyId, jobId: job._id }
}

test.describe.serial("recruiter journey", () => {
  test("new application appears, analysis completes, evidence is shown", async ({ page }) => {
    const errors = collectErrors(page)
    const cand = loadState().candidate
    await signIn(page, "recruiter@tarang.test")
    const { companyId, jobId } = await paymentsUrls(page)
    const base = `/admin/companies/${companyId}/jobs/${jobId}`

    // Wait for the server-side agentic analysis of the E2E candidate (polls the API, max ~3 min).
    let app
    for (let i = 0; i < 60; i++) {
      const data = await (await page.request.get(`/api/jobs/${jobId}/applications`)).json()
      app = data.applications.find((a) => a.email === cand.email)
      if (app && ["complete", "failed"].includes(app.analysisStatus)) break
      await new Promise((r) => setTimeout(r, 4000)) // plain sleep: no dependency on the page staying idle
    }
    expect(app, "E2E application visible to the owning recruiter").toBeTruthy()
    expect(app.analysisStatus).toBe("complete")
    expect(app.aiAnalysis.requirements.length).toBeGreaterThan(3)

    await page.goto(`${base}/applications`)
    await expect(page.getByText("Avg. Semantic Match")).toBeVisible({ timeout: 30_000 })
    await new Promise((r) => setTimeout(r, 1800)) // let Recharts entry animations finish
    await page.screenshot({ path: path.join(SHOTS, "recruiter-applications-dashboard.png"), fullPage: true })

    await page.goto(`${base}/applications/${app._id}`)
    await expect(page.getByText("Evidence Score")).toBeVisible({ timeout: 30_000 })
    await new Promise((r) => setTimeout(r, 1800)) // let Recharts entry animations finish
    await page.screenshot({ path: path.join(SHOTS, "recruiter-applicant-overview.png"), fullPage: true })
    await page.getByRole("button", { name: "Evidence Analysis" }).click()
    await expect(page.getByText("Requirement-by-Requirement Evidence")).toBeVisible()
    await expect(page.getByText(/Demonstrated|Related experience/).first()).toBeVisible()
    await expect(page.getByText("Agentic Pipeline Trace")).toBeVisible()
    await new Promise((r) => setTimeout(r, 1800)) // let Recharts entry animations finish
    await page.screenshot({ path: path.join(SHOTS, "recruiter-evidence-analysis.png"), fullPage: true })
    await page.getByRole("button", { name: "Resume", exact: true }).click()
    await expect(page.getByText("Source Excerpts")).toBeVisible()
    await new Promise((r) => setTimeout(r, 1800)) // let Recharts entry animations finish
    await page.screenshot({ path: path.join(SHOTS, "recruiter-resume-excerpts.png"), fullPage: true })
    expect(errors.filter((e) => !e.includes("favicon"))).toEqual([])
    saveState({ base, appId: app._id })
  })

  test("assistant answers with citations; note persists after reload", async ({ page }) => {
    const { base, appId } = loadState()
    collectErrors(page)
    await signIn(page, "recruiter@tarang.test")
    await page.goto(`${base}/applications/${appId}`)
    await page.getByRole("button", { name: "Ask AI Assistant" }).click()
    await page.getByPlaceholder("Ask about candidates or selection decisions...").fill(
      "Which résumé evidence supports preventing duplicate payments? Cite excerpts.")
    await page.getByRole("button", { name: "Send message" }).click()
    // Wait for the real answer (its candidate legend), not the example id in the welcome text.
    await expect(page.getByText(/A1 = /)).toBeVisible({ timeout: 120_000 })
    await expect(page.locator(".font-mono", { hasText: /^A1:E\d+$/ }).first()).toBeVisible()
    await new Promise((r) => setTimeout(r, 1800)) // let Recharts entry animations finish
    await page.screenshot({ path: path.join(SHOTS, "recruiter-assistant.png"), fullPage: true })

    await page.getByRole("button", { name: "Notes" }).click()
    const note = `E2E note ${Date.now()}: probe idempotency key expiry in interview`
    await page.getByPlaceholder("Add your notes about this candidate...").fill(note)
    await page.getByRole("button", { name: "Save Note" }).click()
    await expect(page.getByText(note)).toBeVisible({ timeout: 15_000 })
    await page.reload()
    await page.getByRole("button", { name: "Notes" }).click()
    await expect(page.getByText(note)).toBeVisible()
  })

  test("analytics page: real charts and semantic talent search", async ({ page }) => {
    const { base } = loadState()
    await signIn(page, "recruiter@tarang.test")
    await page.goto(`${base}/analytics`)
    await expect(page.getByText("Applicant Ranking by Evidence Score")).toBeVisible({ timeout: 30_000 })
    await page.getByRole("button", { name: "Find candidates" }).click()
    await expect(page.getByText("Why it was retrieved").first()).toBeVisible({ timeout: 60_000 })
    await new Promise((r) => setTimeout(r, 1800)) // let Recharts entry animations finish
    await page.screenshot({ path: path.join(SHOTS, "recruiter-analytics-talent-search.png"), fullPage: true })
  })

  test("status change is a recorded human decision (audit trail)", async ({ page }) => {
    const { appId } = loadState()
    await signIn(page, "recruiter@tarang.test")
    const r = await page.request.patch(`/api/applications/${appId}`, { data: { status: "reviewing" } })
    expect(r.status()).toBe(200)
    const app = await (await page.request.get(`/api/applications/${appId}`)).json()
    const last = app.statusHistory[app.statusHistory.length - 1]
    expect(last.to).toBe("reviewing")
    expect(last.by).toBe("Nandini Rao")
  })
})
