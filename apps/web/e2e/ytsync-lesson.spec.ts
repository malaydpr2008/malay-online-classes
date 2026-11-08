// Slice 007a US2 (FR-020, FR-021a): a lesson synced from a YouTube playlist shows YouTube's
// description as "About this video" in English and (as the English fallback) in Hindi, with safe
// links. Data: `seed_ytsync` (recorded playlist PLmocDemo01; the first lesson is published).
// Title updates after a sync are proven by the API tests (ytsync/tests/test_sync_updates.py).
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { ready } from "./helpers/account";

async function seriousViolations(page: import("@playwright/test").Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  return results.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.id}: ${v.nodes[0]?.target}`);
}

const LESSON = "/courses/physics-on-youtube/motion-in-a-straight-line";

test("a synced lesson shows About this video in both languages", async ({ page }) => {
  await ready(page, LESSON);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/Motion in a straight line/);
  const about = page.getByRole("region", { name: en.lesson.aboutVideo });
  await expect(about).toBeVisible();
  await expect(about).toContainText("Distance, displacement and speed.");
  const link = about.getByRole("link", { name: "https://example.com/motion" });
  await expect(link).toHaveAttribute("rel", "nofollow ugc noopener noreferrer");

  await ready(page, `/hi${LESSON}`);
  await expect(page.getByRole("region", { name: hi.lesson.aboutVideo })).toContainText(
    "Distance, displacement and speed.",
  );
  for (const theme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: theme });
    await ready(page, LESSON);
    expect(await seriousViolations(page), theme).toEqual([]);
  }
});

test("draft synced lessons are not public", async ({ page }) => {
  const response = await page.goto("/courses/physics-on-youtube/graphs-of-motion");
  expect(response?.status()).toBe(404);
});
