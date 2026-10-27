import { defineConfig, devices } from "@playwright/test";

// UI end-to-end tests. In Docker (docker-compose.e2e.yml) BASE_URL points at the `web` container;
// locally run the app yourself (API + `npm run dev`) and use BASE_URL=http://localhost:5173.
export default defineConfig({
  testDir: "./e2e",
  outputDir: "./e2e-results/artifacts",
  fullyParallel: false,
  workers: 1, // one API and one database: specs must not race each other
  timeout: 180_000,
  expect: { timeout: 20_000 },
  retries: 0,
  reporter: [["list"], ["html", { outputFolder: "./e2e-results/report", open: "never" }]],
  use: {
    baseURL: process.env.BASE_URL || "http://localhost:5173",
    locale: "uk-UA",
    viewport: { width: 1440, height: 900 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } }],
});
