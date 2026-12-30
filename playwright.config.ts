import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.spec.ts",
  timeout: 240000,
  workers: 1,
  expect: { timeout: 70000 },
  use: {
    baseURL: "http://127.0.0.1:3038",
    launchOptions: { executablePath: process.env.CHROMIUM_PATH || undefined },
    viewport: { width: 1366, height: 900 },
  },
  webServer: {
    command: "uv run uvicorn app.main:app --port 3038",
    url: "http://127.0.0.1:3038/api/health",
    reuseExistingServer: false,
    env: { DATABASE_URL: "", LEDGER_PATH: ".runtime/browser-final.sqlite" },
  },
});
