import { test, expect } from "@playwright/test"
import fs from "node:fs"
import path from "node:path"
import { CANDIDATE, DEMO_PASSWORD, RESUMES, RUN_ID, SHOTS, collectErrors, saveState, signIn } from "./helpers.mjs"

const stamp = RUN_ID
const E2E_EMAIL = CANDIDATE.email

test.describe.serial("candidate journey", () => {
  test("sign up as a new fictional candidate", async ({ page }) => {
    await page.goto("/signup")
    await page.locator('input[name="name"]').fill(`E2E Candidate ${stamp}`)
    await page.locator('input[name="email"]').fill(E2E_EMAIL)
    await page.locator('input[name="phoneNumber"]').fill("9000012345")
    await page.locator("#user").click()
    await page.locator('input[name="password"]').fill(DEMO_PASSWORD)
    await page.locator('input[name="confirmPassword"]').fill(DEMO_PASSWORD)
    await page.locator('button[type="submit"]').click()
    await page.waitForURL(/signin/, { timeout: 30_000 })
    saveState({ candidate: CANDIDATE })
  })

  test("upload résumé on dashboard, see parse report and semantic recommendations", async ({ page }) => {
    const errors = collectErrors(page)
    await signIn(page, E2E_EMAIL)
    await page.goto("/dashboard")
    // Invalid file is rejected with a clear message (no crash).
    const bad = path.join(path.dirname(new URL(import.meta.url).pathname), "not-a-resume.pdf")
    fs.writeFileSync(bad, "this is plain text pretending to be a pdf")
    await page.getByTestId("resume-input").setInputFiles(bad)
    await expect(page.getByText(/Only PDF and DOCX/)).toBeVisible({ timeout: 30_000 })
    // Real résumé.
    await page.getByTestId("resume-input").setInputFiles(path.join(RESUMES, "nikhil.pdf"))
    await expect(page.getByText(/nikhil\.pdf parsed/)).toBeVisible({ timeout: 60_000 })
    await expect(page.getByText("Recommended for you")).toBeVisible({ timeout: 60_000 })
    await expect(page.getByText(/Similarity 0\.\d\d/).first()).toBeVisible()
    await page.screenshot({ path: path.join(SHOTS, "candidate-dashboard-recommendations.png"), fullPage: true })
    // The only expected failure is the deliberately invalid upload above.
    expect(errors.filter((e) => !e.includes("favicon") && e !== "HTTP 422 POST /api/users/resume")).toEqual([])
  })

  test("apply to the payments role from the jobs page; duplicate is refused", async ({ page }) => {
    await signIn(page, E2E_EMAIL)
    await page.goto("/jobs?q=Payments")
    const card = page.locator("div.border, div.rounded-lg").filter({ hasText: "Backend Software Engineer — Payments" })
    await page.getByRole("button", { name: "Learn More & Apply" }).first().click()
    await expect(page.getByText("Apply for Backend Software Engineer — Payments")).toBeVisible()
    await page.locator('input[name="fullName"]').fill(`E2E Candidate ${stamp}`)
    await page.locator('input[name="email"]').fill(E2E_EMAIL)
    await page.locator('input[name="phone"]').fill("9000012345")
    await page.locator('input[type="file"]').setInputFiles(path.join(RESUMES, "nikhil.pdf"))
    // Consent is required before submitting.
    await expect(page.getByRole("button", { name: "Submit Application" })).toBeDisabled()
    await page.getByTestId("consent-checkbox").check()
    await page.getByRole("button", { name: "Submit Application" }).click()
    await expect(page.getByRole("heading", { name: "Application Submitted!" })).toBeVisible({ timeout: 90_000 })
    await page.screenshot({ path: path.join(SHOTS, "candidate-application-submitted.png") })
    void card

    // Duplicate submission → 409 with a clear message.
    await page.goto("/jobs?q=Payments")
    await page.getByRole("button", { name: "Learn More & Apply" }).first().click()
    await page.locator('input[name="fullName"]').fill(`E2E Candidate ${stamp}`)
    await page.locator('input[name="email"]').fill(E2E_EMAIL)
    await page.locator('input[name="phone"]').fill("9000012345")
    await page.locator('input[type="file"]').setInputFiles(path.join(RESUMES, "nikhil.pdf"))
    await page.getByTestId("consent-checkbox").check()
    await page.getByRole("button", { name: "Submit Application" }).click()
    await expect(page.getByText(/already applied/).first()).toBeVisible({ timeout: 30_000 })
  })

  test("application history persists after reload", async ({ page }) => {
    await signIn(page, E2E_EMAIL)
    await page.goto("/dashboard/applications")
    await expect(page.getByText("Backend Software Engineer — Payments")).toBeVisible({ timeout: 30_000 })
    await expect(page.getByText("Tarang Payments (Demo)")).toBeVisible()
    await page.reload()
    await expect(page.getByText("Backend Software Engineer — Payments")).toBeVisible()
    await page.screenshot({ path: path.join(SHOTS, "candidate-my-applications.png") })
  })

  test("candidate replaces the résumé on an application (changed evidence)", async ({ page }) => {
    await signIn(page, E2E_EMAIL)
    await page.goto("/dashboard/applications")
    await expect(page.getByText("Backend Software Engineer — Payments")).toBeVisible({ timeout: 30_000 })
    await page.locator('label:has-text("Update résumé") input[type="file"]').first().setInputFiles(path.join(RESUMES, "nikhil.pdf"))
    await expect(page.getByText(/analysis re-queued/i)).toBeVisible({ timeout: 60_000 })
  })
})
