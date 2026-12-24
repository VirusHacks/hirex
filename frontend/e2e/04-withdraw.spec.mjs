import { test, expect } from "@playwright/test"
import { loadState, signIn } from "./helpers.mjs"

test("candidate withdraws the application; its data is deleted and the recruiter no longer sees it", async ({ page, browser }) => {
  const { appId, candidate, base } = loadState()
  const jobId = base.split("/jobs/")[1]
  await signIn(page, candidate.email)
  await page.goto("/dashboard/applications")
  page.once("dialog", (d) => d.accept())
  await page.getByRole("button", { name: "Withdraw" }).first().click()
  await expect(page.getByText(/withdrawn and its data deleted/i)).toBeVisible({ timeout: 30_000 })
  expect((await page.request.get(`/api/applications/${appId}`)).status()).toBe(404)

  const ctx = await browser.newContext()
  const rec = await ctx.newPage()
  await signIn(rec, "recruiter@tarang.test")
  const data = await (await rec.request.get(`/api/jobs/${jobId}/applications`)).json()
  expect(data.applications.find((a) => a._id === appId)).toBeUndefined()
  await ctx.close()
})
