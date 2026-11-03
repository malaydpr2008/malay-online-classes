// Slice 003 US2: course landing and lesson reader, in English and Hindi (seeded by `seed_courses`).
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const COURSE = "/courses/algebra-basics";
const DEVANAGARI = /[ऀ-ॿ]/;
const LESSONS = [
  "what-is-a-variable",
  "writing-expressions",
  "like-terms",
  "brackets",
  "one-step-equations",
  "two-step-equations",
];

test("landing: sections in order, curriculum, Course JSON-LD, start learning", async ({ page }) => {
  await page.goto(COURSE);
  await expect(page.getByRole("heading", { level: 1, name: "Algebra basics" })).toBeVisible();
  const headings = await page.locator("main h2").allTextContents();
  expect(headings.slice(0, 3)).toEqual(["What you'll learn", "Course contents", "About this course"]);
  const chapters = page.locator("section[aria-labelledby='curriculum'] details");
  await expect(chapters).toHaveCount(3);
  await expect(chapters.first()).toHaveAttribute("open", "");
  const data = JSON.parse((await page.locator('script[type="application/ld+json"]').textContent()) ?? "[]");
  expect(data[0]["@type"]).toBe("Course");
  expect(data[0].isAccessibleForFree).toBe(true);
  await page.getByRole("link", { name: "Start learning" }).click();
  await expect(page).toHaveURL(`${COURSE}/${LESSONS[0]}`);
});

test("reader: Next through every lesson across chapters, then back to the course", async ({ page }) => {
  await page.goto(`${COURSE}/${LESSONS[0]}`);
  for (const [index, slug] of LESSONS.entries()) {
    await expect(page).toHaveURL(`${COURSE}/${slug}`);
    await expect(page.getByText(`Lesson ${index + 1} of ${LESSONS.length}`)).toBeVisible();
    if (index < LESSONS.length - 1) await page.locator('a[rel="next"]').click();
  }
  await page.getByRole("link", { name: /Back to the course/ }).click();
  await expect(page).toHaveURL(COURSE);
  await page.goto(`${COURSE}/${LESSONS[2]}`);
  await page.locator('a[rel="prev"]').click();
  await expect(page).toHaveURL(`${COURSE}/${LESSONS[1]}`);
});

test("reader: TOC links jump to headings; text size survives a reload", async ({ page, isMobile }) => {
  await page.goto(`${COURSE}/two-step-equations`);
  if (isMobile) await page.locator("summary", { hasText: "On this page" }).click();
  await page
    .getByRole("navigation", { name: "On this page" })
    .getByRole("link", { name: "Check your answer" })
    .first()
    .click();
  await expect(page).toHaveURL(/#check-your-answer$/);
  await page.getByRole("button", { name: "Larger text" }).click();
  await expect(page.locator("#reader")).toHaveAttribute("data-reader-size", "lg");
  await page.reload();
  await expect(page.locator("#reader")).toHaveAttribute("data-reader-size", "lg");
  await expect(page.getByRole("button", { name: "Larger text" })).toBeDisabled();
});

test("Hindi reader: Hindi content and language", async ({ page }) => {
  await page.goto(`/hi${COURSE}/two-step-equations`);
  await expect(page.locator("html")).toHaveAttribute("lang", "hi");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(DEVANAGARI);
  await expect(page.getByTestId("fallback-notice")).toHaveCount(0);
  const lineHeight = await page
    .locator(".reader-body p")
    .first()
    .evaluate((el) => parseFloat(getComputedStyle(el).lineHeight) / parseFloat(getComputedStyle(el).fontSize));
  expect(lineHeight).toBeGreaterThanOrEqual(1.75);
});

test("unknown course and lesson are 404", async ({ page }) => {
  expect((await page.goto("/courses/no-such-course"))?.status()).toBe(404);
  expect((await page.goto(`${COURSE}/no-such-lesson`))?.status()).toBe(404);
});

test("landing and reader have no serious accessibility violations", async ({ page }) => {
  for (const path of [COURSE, `/hi${COURSE}`, `${COURSE}/two-step-equations`]) {
    await page.goto(path);
    const results = await new AxeBuilder({ page }).analyze();
    const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(serious, `${path}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
  }
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });

  test("the reader still works: body, TOC, curriculum and Next", async ({ page }) => {
    await page.goto(`${COURSE}/two-step-equations`);
    await expect(page.getByRole("heading", { level: 2, name: "Check your answer" })).toBeVisible();
    // without the tabs script, the curriculum section shows on mobile after the lesson
    await expect(page.locator("#lesson-notes")).toBeVisible();
    await page.goto(`${COURSE}/${LESSONS[0]}`);
    await page.locator('a[rel="next"]').click();
    await expect(page).toHaveURL(`${COURSE}/${LESSONS[1]}`);
  });
});
