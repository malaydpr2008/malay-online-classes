import { defineConfig, devices } from "@playwright/test";

// Slice 018b: `just block-shots` (e2e/tools/block-shots.ts). Runs only against the CI-like production stack
// (`just shots-up` in the dev VM), never the dev server; BLOCK_SHOTS_URL is set by the recipe.
const baseURL = process.env.BLOCK_SHOTS_URL;
if (!baseURL) throw new Error("block-shots needs BLOCK_SHOTS_URL (the compose.ci.yml stack): run `just block-shots`");

export default defineConfig({
  testDir: ".",
  testMatch: "block-shots.ts",
  timeout: 15 * 60_000,
  reporter: "list",
  use: { ...devices["Desktop Chrome"], baseURL },
});
