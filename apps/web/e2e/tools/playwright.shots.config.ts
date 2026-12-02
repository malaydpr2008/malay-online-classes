import { defineConfig, devices } from "@playwright/test";

// Slice 016a: `just ui-shots <group>` (e2e/tools/ui-shots.ts). Runs only against the CI-like production stack
// (never the dev server: it recompiles while shooting); E2E_BASE_URL is set by the recipe.
const baseURL = process.env.E2E_BASE_URL;
if (!baseURL) throw new Error("ui-shots needs E2E_BASE_URL (the compose.ci.yml stack): run `just ui-shots <group>`");

export default defineConfig({
  testDir: ".",
  testMatch: "ui-shots.ts",
  timeout: 30 * 60_000,
  reporter: "list",
  use: { baseURL, ...devices["Desktop Chrome"] },
});
