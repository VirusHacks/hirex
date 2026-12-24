import { test, expect, request as pwRequest } from "@playwright/test"
import { loadState, signIn } from "./helpers.mjs"

function ids() {
  const s = loadState()
  return { appId: s.appId, jobId: s.base.split("/jobs/")[1], cand: s.candidate }
}

test("unauthenticated requests are refused", async ({ baseURL }) => {
  const { appId, jobId } = ids()
  const anon = await pwRequest.newContext({ baseURL })
  expect((await anon.get(`/api/jobs/${jobId}/applications`)).status()).toBe(401)
  expect((await anon.get(`/api/applications/${appId}`)).status()).toBe(401)
  expect((await anon.post(`/api/ai/agent`, { data: { jobId, messages: [{ role: "user", content: "hi" }] } })).status()).toBe(401)
})

test("another company's recruiter cannot read applications, résumés or ask the assistant", async ({ page }) => {
  const { appId, jobId } = ids()
  await signIn(page, "recruiter@vaidya.test")
  expect((await page.request.get(`/api/jobs/${jobId}/applications`)).status()).toBe(403)
  expect((await page.request.get(`/api/applications/${appId}`)).status()).toBe(403)
  expect((await page.request.get(`/api/applications/${appId}/resume`)).status()).toBe(403)
  expect((await page.request.post(`/api/ai/agent`, { data: { jobId, applicationId: appId, messages: [{ role: "user", content: "summarise" }] } })).status()).toBe(403)
  expect((await page.request.patch(`/api/applications/${appId}`, { data: { status: "rejected" } })).status()).toBe(403)
})

test("a candidate sees their own application without recruiter analysis, and nothing else", async ({ page }) => {
  const { appId, jobId, cand } = ids()
  await signIn(page, cand.email)
  const own = await page.request.get(`/api/applications/${appId}`)
  expect(own.status()).toBe(200)
  const body = await own.json()
  expect(body.aiAnalysis).toBeUndefined()
  expect(body.notes).toBeUndefined()
  expect((await page.request.get(`/api/jobs/${jobId}/applications`)).status()).toBe(403)
  expect((await page.request.patch(`/api/applications/${appId}`, { data: { status: "hired" } })).status()).toBe(403)
  expect((await page.request.get(`/api/applications/000000000000000000000000`)).status()).toBe(404)
})
