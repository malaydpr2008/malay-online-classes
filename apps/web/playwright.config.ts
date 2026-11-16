import { defineConfig, devices } from "@playwright/test";
import { GATE, slow } from "./e2e/helpers/gate";

// Default (`just e2e`): Playwright starts the local *production* build on :3100 itself — the dev
// server reloads while compiling and makes E2E flaky. CI (and `just e2e-ci`) set E2E_BASE_URL to
// the compose.ci.yml stack instead.
const externalBaseURL = process.env.E2E_BASE_URL;
const baseURL = externalBaseURL ?? "http://127.0.0.1:3100";
const H264_SPECS = /(video-player|video-embed|masterclass)\.spec\.ts/;

export default defineConfig({
  testDir: "./e2e",
  timeout: slow(60_000),
  expect: { timeout: slow(10_000) },
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: GATE ? 2 : process.env.CI ? 1 : 0, // the deploy gate VM is slow on purpose (home-cloud R17)
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL,
    trace: "retain-on-failure",
  },
  webServer: externalBaseURL
    ? undefined
    : {
        command: "pnpm start --port 3100",
        url: baseURL,
        reuseExistingServer: !process.env.CI,
        timeout: 120_000,
        env: { NEXT_PUBLIC_SITE_URL: baseURL },
      },
  projects: [
    { name: "desktop-chromium", use: { ...devices["Desktop Chrome"] }, testIgnore: H264_SPECS },
    // Playwright's bundled Chromium has no H.264/AAC: specs that play our HLS run in Google Chrome
    // (preinstalled on GitHub runners; 004 research R16)
    { name: "desktop-chrome", use: { ...devices["Desktop Chrome"], channel: "chrome" }, testMatch: H264_SPECS },
    {
      name: "mobile-webkit",
      use: { ...devices["iPhone 13"], viewport: { width: 360, height: 780 } },
    },
  ],
});
