// Slice 003 US3: catalog rows, filters in the URL, empty state, subject pages (seeded by `seed_courses`,
// plus slice 004's `seed_videos` course "Shapes on video": a beginner Mathematics series).
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "./helpers/test";

const DEVANAGARI = /[ऀ-ॿ]/;

async function openFilters(page: Page) {
  // mobile: the form sits in a disclosure; desktop: a sidebar
  const summary = page.locator("summary", { hasText: "Filters" });
  if ((await summary.isVisible()) && (await visibleForm(page).count()) === 0) await summary.click();
}

function visibleForm(page: Page) {
  return page.locator("form[data-catalog-form]:visible");
}

test("unfiltered catalog shows rows: featured, paths and one per subject", async ({ page }) => {
  await page.goto("/courses");
  await expect(page.getByRole("heading", { level: 1, name: "Courses" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Featured courses" }).getByTestId("course-card")).not.toHaveCount(0);
  await expect(page.getByRole("region", { name: "Learning paths" }).getByTestId("path-card")).not.toHaveCount(0);
  await expect(page.getByRole("region", { name: "Mathematics" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Computer" })).toBeVisible();
});

test("filters go into the URL and the URL reproduces the results", async ({ page, browser }) => {
  // level=beginner keeps out courses-author.spec.ts's intermediate text course, published while this runs in parallel
  await page.goto("/courses?level=beginner");
  await openFilters(page);
  await visibleForm(page)
    .getByLabel(/Mathematics/)
    .check();
  await expect(page).toHaveURL(/subject=mathematics/);
  await openFilters(page);
  await visibleForm(page)
    .getByLabel(/Text course/)
    .check();
  await expect(page).toHaveURL(/format=text/);
  await expect(page.getByRole("heading", { name: "1 course" })).toBeVisible();
  const url = page.url();
  const titles = await page.getByTestId("course-card").getByRole("heading").allTextContents();
  expect(titles).toEqual(["Algebra basics"]);

  const fresh = await browser.newContext();
  const other = await fresh.newPage();
  await other.goto(url);
  expect(await other.getByTestId("course-card").getByRole("heading").allTextContents()).toEqual(titles);
  await fresh.close();
});

test("OR within a facet, AND across facets", async ({ page }) => {
  // series include the seeded video course and the YouTube-synced course (seed_ytsync, slice 007a).
  // level=beginner keeps out courses-author.spec.ts's intermediate text course, published while this runs in parallel.
  await page.goto("/courses?format=text&format=series&level=beginner");
  await expect(page.getByRole("heading", { name: "4 courses" })).toBeVisible();
  await page.goto("/courses?format=series&subject=mathematics");
  await expect(page.getByRole("heading", { name: "2 courses" })).toBeVisible();
  await page.goto("/courses?format=text&subject=computer");
  await expect(page.getByRole("heading", { name: "No courses", exact: true })).toBeVisible();
});

test("no match: empty state with clear filters", async ({ page }) => {
  await page.goto("/courses?level=advanced");
  await expect(page.getByText("No courses match these filters")).toBeVisible();
  await page.getByRole("link", { name: "Clear filters" }).last().click();
  await expect(page).toHaveURL(/\/courses$/);
  await expect(page.getByRole("region", { name: "Featured courses" })).toBeVisible();
});

test("unknown filter values are ignored", async ({ page }) => {
  const response = await page.goto("/courses?format=video&subject=nope&level=beginner&junk=1");
  expect(response?.status()).toBe(200);
  await expect(page.getByRole("heading", { name: "4 courses" })).toBeVisible(); // + seed_ytsync
});

test("subject pages in English and Hindi", async ({ page }) => {
  await page.goto("/subjects/mathematics");
  await expect(page.getByRole("heading", { level: 1, name: "Mathematics" })).toBeVisible();
  // + the seeded video course, masterclass and YouTube-synced course; courses-author.spec.ts may have its own
  // Mathematics course published for a moment in the other worker
  await expect(page.getByTestId("course-card").filter({ hasNotText: "Fractions made easy" })).toHaveCount(4);
  await page.goto("/hi/subjects/mathematics");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(DEVANAGARI);
  expect((await page.goto("/subjects/no-such-subject"))?.status()).toBe(404);
});

test("catalog pages have no serious accessibility violations", async ({ page }) => {
  for (const path of ["/courses", "/hi/courses", "/courses?subject=mathematics", "/subjects/computer"]) {
    await page.goto(path);
    const results = await new AxeBuilder({ page }).analyze();
    const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(serious, `${path}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
  }
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });

  test("the filter form submits to the same URL scheme", async ({ page }) => {
    await page.goto("/courses");
    await openFilters(page);
    const form = visibleForm(page);
    await form.getByLabel(/Computer/).check();
    await form.getByRole("button", { name: "Apply filters" }).click();
    await expect(page).toHaveURL(/subject=computer/);
    await expect(page.getByRole("heading", { name: "1 course" })).toBeVisible();
  });
});

test("the catalog fits a phone: its rows scroll, not the page", async ({ page, isMobile }) => {
  test.skip(!isMobile, "only narrow screens can overflow");
  await page.goto("/courses");
  const widths = await page.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]);
  expect(widths[0]).toBeLessThanOrEqual(widths[1] as number);
});
