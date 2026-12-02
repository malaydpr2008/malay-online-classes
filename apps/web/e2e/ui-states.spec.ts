// Slice 016a US6 (FR-015): designed loading, empty and not-found states, without layout shift.
import { signUpAndVerify } from "./helpers/account";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

test.skip(({ browserName }) => browserName === "webkit", "state checks run once (desktop Chromium)");

test("a new account's My Learning shows drawn empty states with a way forward", async ({ page }) => {
  await signUpAndVerify(page, "states");
  await page.goto("/me/learning");
  const section = page.getByTestId("learning-in-progress");
  await expect(section.getByRole("heading", { level: 3, name: en.learning.empty.inProgress })).toBeVisible();
  await expect(section.locator("svg[aria-hidden=true]").first()).toBeVisible();
  await expect(section.getByRole("link", { name: en.learning.browseCourses })).toHaveAttribute("href", "/courses");
  await expect(section).toHaveAttribute("aria-busy", "false");
});

test("a search with no results shows the search drawing and two next steps", async ({ page }) => {
  await page.goto("/search?q=zzzzqx");
  await expect(page.getByRole("heading", { name: en.search.empty.replace("{query}", "zzzzqx") })).toBeVisible();
  await expect(page.getByRole("link", { name: en.search.browseCourses })).toBeVisible();
  await expect(page.getByRole("link", { name: en.search.browseAnswers })).toBeVisible();
});

for (const path of ["/no-such-page", "/hi/no-such-page"]) {
  test(`${path}: the bilingual not-found page in the new look, with ways back`, async ({ page }) => {
    const response = await page.goto(path);
    expect(response?.status()).toBe(404);
    const notFound = page.getByTestId("not-found");
    await expect(notFound.getByRole("heading", { level: 1, name: en.notFound.title })).toBeVisible();
    await expect(notFound.getByRole("heading", { level: 2, name: hi.notFound.title })).toBeVisible();
    await expect(notFound.getByRole("link", { name: en.notFound.backHome })).toBeVisible();
    await expect(notFound.getByRole("link", { name: en.notFound.courses })).toHaveAttribute("href", "/courses");
  });
}

test("a slow, empty discussion shows a comment-shaped skeleton and moves nothing when it arrives", async ({ page }) => {
  // Other specs comment on lessons in parallel: answer with an empty first page so the result is deterministic.
  await page.route("**/api/v1/engagement/lesson/*/comments/**", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 2500));
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), results: [], pinned: null, next: null } });
  });
  await page.addInitScript(() => {
    const w = window as unknown as { __shifts: number[] };
    w.__shifts = [];
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries() as (PerformanceEntry & { value: number; hadRecentInput: boolean })[]) {
        if (!entry.hadRecentInput) w.__shifts.push(entry.value);
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
  await page.goto("/courses/algebra-basics/what-is-a-variable");
  const discussion = page.getByTestId("discussion").locator("visible=true");
  // jump straight to it, with the footer in view: the case where a growing discussion used to push it (0.16)
  await discussion.evaluate((element) => element.scrollIntoView({ block: "center" }));
  await expect(discussion.locator("ul[aria-hidden=true] .ui-skeleton").first()).toBeVisible();
  await expect(discussion.locator("ul[aria-hidden=true] .ui-skeleton")).toHaveCount(0, { timeout: 15_000 });
  await expect(discussion.getByRole("heading", { level: 3 })).toBeVisible();
  // loader, skeleton and the drawn empty state share one shape (DiscussionSkeleton slots)
  const total = await page.evaluate(() =>
    (window as unknown as { __shifts: number[] }).__shifts.reduce((sum, value) => sum + value, 0),
  );
  expect(total).toBeLessThan(0.01);
});
