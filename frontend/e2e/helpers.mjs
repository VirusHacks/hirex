import path from "node:path"
import { fileURLToPath } from "node:url"

export const DEMO_PASSWORD = "HireX-demo-2026" // fictional local demo password (backend/demo/dataset.py)
export const SHOTS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../docs/restoration/screenshots")
export const RESUMES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../backend/demo/resumes")

export async function signIn(page, email, password = DEMO_PASSWORD) {
  await page.goto("/signin")
  await page.getByPlaceholder("name@example.com").fill(email)
  await page.getByPlaceholder("••••••••").fill(password)
  await page.getByRole("button", { name: "Sign in", exact: true }).click()
  await page.waitForURL((u) => !u.pathname.startsWith("/signin"), { timeout: 30_000 })
}

export function collectErrors(page) {
  const errors = []
  // "Failed to load resource" console lines duplicate the response events below (which carry the URL).
  page.on("console", (m) => m.type() === "error" && !m.text().startsWith("Failed to load resource") && errors.push(m.text()))
  page.on("pageerror", (e) => errors.push(String(e)))
  page.on("crash", () => console.log("[e2e] RENDERER CRASH on", page.url()))
  page.context().browser()?.on("disconnected", () => console.log("[e2e] BROWSER DISCONNECTED"))
  page.on("response", (r) => r.status() >= 400 && errors.push(`HTTP ${r.status()} ${r.request().method()} ${new URL(r.url()).pathname}`))
  return errors
}

import fs from "node:fs"
const STATE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), ".e2e-state.json")
export const RUN_ID = process.env.E2E_RUN_ID
export const CANDIDATE = { email: `e2e.candidate.${RUN_ID}@candidates.test`, name: `E2E Candidate ${RUN_ID}` }
export function saveState(patch) {
  const cur = fs.existsSync(STATE) ? JSON.parse(fs.readFileSync(STATE, "utf8")) : {}
  fs.writeFileSync(STATE, JSON.stringify({ ...cur, ...patch, runId: RUN_ID }))
}
export function loadState() {
  const s = JSON.parse(fs.readFileSync(STATE, "utf8"))
  if (s.runId !== RUN_ID) throw new Error("state from a different run; run the full suite")
  return s
}
