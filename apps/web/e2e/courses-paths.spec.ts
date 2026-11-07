// Slice 003 US4: learning paths (seeded path "first-steps": Algebra basics, then Python for beginners).
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const DEVANAGARI = /[ऀ-ॿ]/;

test("paths list and a path's stepper with notes; Start the path opens the first course", async ({ page }) => {
  await page.goto("/paths");
  await expect(page.getByRole("heading", { level: 1, name: "Learning paths" })).toBeVisible();
  const card = page.getByTestId("path-card").getByRole("link", { name: "First steps" });
  // the build cached this page before the data was seeded: the first request can get the empty copy, and refreshes it
  await expect(async () => {
    await page.reload();
    await expect(card).toBeVisible({ timeout: 1_000 });
  }).toPass({ timeout: 10_000 });
  await card.click();
  await expect(page).toHaveURL(/\/paths\/first-steps$/);
  const steps = page.locator("section[aria-labelledby='path-steps'] li");
  await expect(steps).toHaveCount(2);
  await expect(steps.nth(0)).toContainText("Algebra basics");
  await expect(steps.nth(1)).toContainText("Do this after Algebra basics");
  await page.getByRole("link", { name: "Start the path" }).click();
  await expect(page).toHaveURL(/\/courses\/algebra-basics$/);
  await expect(page.getByRole("region", { name: "Learning paths with this course" })).toBeVisible();
});

test("Hindi path page", async ({ page }) => {
  await page.goto("/hi/paths/first-steps");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(DEVANAGARI);
  await expect(page.getByTestId("fallback-notice")).toHaveCount(0);
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);
});

test("unknown path is 404", async ({ page }) => {
  expect((await page.goto("/paths/no-such-path"))?.status()).toBe(404);
});
