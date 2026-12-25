// E2E against the running local stack (web :3000, AI service :8000, Mongo, Qdrant, seeded demo data).
import { defineConfig } from "@playwright/test"

// One id per run, inherited by workers, so specs agree on the fictional candidate they create.
process.env.E2E_RUN_ID ||= String(Date.now())

export default defineConfig({
  testDir: "./e2e",
  timeout: 240_000,
  workers: 1,
  // Desktop Chrome under Playwright intermittently disconnects on this macOS setup (browser-level, no renderer crash).
  // Retries are reported per test in e2e-results.json and docs/restoration/TEST_REPORT.md.
  retries: 2,
  fullyParallel: false,
  reporter: [["list"], ["json", { outputFile: "e2e-results.json" }]],
  use: {
    baseURL: process.env.E2E_BASE_URL || "http://localhost:3000",
    channel: process.env.E2E_CHANNEL || "chrome", // uses the installed Google Chrome
    headless: true,
    // Desktop Chrome in headless mode on macOS logs GPU display-link errors and can drop the page; software rendering is stable.
    launchOptions: { args: ["--disable-gpu", "--disable-software-rasterizer=false", "--use-angle=swiftshader"] },
    viewport: { width: 1440, height: 900 },
    screenshot: "only-on-failure",
  },
})
