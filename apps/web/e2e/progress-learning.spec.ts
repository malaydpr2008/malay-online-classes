// Slice 005 US4 (FR-020–FR-024): My Learning, the "Continue learning" row, rings, paths, Most watched.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { ready, signUpAndVerify } from "./helpers/account";
import { ARTICLE } from "./helpers/progress";

const COURSE = "/courses/algebra-basics";

async function complete(page: import("@playwright/test").Page, path = ARTICLE) {
  await ready(page, path);
  await page.getByTestId("mark-complete").click();
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
}

test("a new Learner sees helpful empty states and no row", async ({ page }) => {
  await signUpAndVerify(page, "learning-empty");
  await ready(page, "/me/learning");
  await expect(page.getByTestId("coming-soon")).toHaveCount(0);
  await expect(page.getByTestId("learning-in-progress")).toContainText("Courses you start will appear here.");
  await expect(page.getByTestId("learning-completed")).toContainText("Courses you finish will appear here.");
  await expect(page.getByTestId("learning-paths")).toContainText("Learning paths you start will appear here.");
  await ready(page, "/courses");
  await expect(page.getByTestId("continue-learning")).toBeHidden();
});

test("progress reaches My Learning, the home and catalog rows, and course rings", async ({ page }) => {
  await signUpAndVerify(page, "learning-row");
  await complete(page);

  await ready(page, "/me/learning");
  const section = page.getByTestId("learning-in-progress");
  await expect(section.getByRole("heading", { name: "Algebra basics" })).toBeVisible();
  await expect(section).toContainText(/1 of \d+ lessons complete/);
  await expect(section.getByRole("link", { name: /^Next: / })).toBeVisible();

  for (const path of ["/", "/courses"]) {
    await ready(page, path);
    const row = page.getByTestId("continue-learning").first();
    await expect(row).toBeVisible();
    await expect(row.getByRole("heading", { name: "Continue learning" })).toBeVisible();
    await expect(row.getByRole("link", { name: /Algebra basics/ })).toHaveAttribute(
      "href",
      /\/courses\/algebra-basics\//,
    );
    await expect(row).toContainText(/\d+% complete/);
  }

  await ready(page, "/courses");
  await expect(page.locator("[data-testid='course-card'] .progress-ring").first()).toHaveAttribute(
    "aria-label",
    /\d+% complete/,
  );

  await ready(page, "/hi/courses");
  await expect(page.getByTestId("continue-learning").first()).toContainText("सीखना जारी रखें");
});

test("the row costs a signed-in Learner almost no layout shift (SC-004)", async ({ page, browserName, isMobile }) => {
  test.skip(browserName !== "chromium" || isMobile, "layout-shift entries are a Chromium API");
  await page.addInitScript(() => {
    const totals = { cls: 0 };
    (window as never as { __cls: { cls: number } }).__cls = totals;
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries() as (PerformanceEntry & { value: number; hadRecentInput: boolean })[]) {
        if (!entry.hadRecentInput) totals.cls += entry.value;
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
  await signUpAndVerify(page, "learning-cls");
  await complete(page);
  const measure = async () => {
    await ready(page, "/");
    await expect(page.getByTestId("continue-learning")).toBeVisible();
    await page.waitForTimeout(500);
    return page.evaluate(() => (window as never as { __cls: { cls: number } }).__cls.cls);
  };
  const first = await measure();
  const returning = await measure();
  console.log(`CLS signed in: first visit ${first.toFixed(4)}, returning ${returning.toFixed(4)}`);
  expect(returning).toBeLessThanOrEqual(0.1);
});

test("a filtered catalog has no row", async ({ page }) => {
  await signUpAndVerify(page, "learning-filter");
  await complete(page);
  await ready(page, "/courses?level=beginner");
  await expect(page.getByTestId("continue-learning")).toHaveCount(0);
});

test("a completed course moves to Completed and leaves the row", async ({ page, request }) => {
  await signUpAndVerify(page, "learning-done");
  const response = await request.get(`/api/v1/courses/algebra-basics/`);
  const body = await response.json();
  const paths: string[] = body.chapters.flatMap((chapter: { lessons: { path: string }[] }) =>
    chapter.lessons.map((lesson) => lesson.path),
  );
  for (const path of paths) await complete(page, path);
  await ready(page, "/me/learning");
  await expect(page.getByTestId("learning-completed").getByRole("heading", { name: "Algebra basics" })).toBeVisible();
  await expect(page.getByTestId("learning-in-progress")).not.toContainText("Algebra basics");
  await ready(page, "/");
  await expect(page.getByTestId("continue-learning")).toBeHidden();
  await ready(page, COURSE);
  await expect(page.getByTestId("course-progress")).toContainText(`${paths.length} of ${paths.length}`);
});

test("a path shows progress and Continue path goes to the first unfinished course", async ({ page, request }) => {
  const list = await (await request.get("/api/v1/learning-paths/")).json();
  const detail = await (await request.get(`/api/v1/learning-paths/${list[0].slug}/`)).json();
  const firstCourse = detail.items[0].course;
  const course = await (await request.get(`/api/v1/courses/${firstCourse.slug}/`)).json();

  await signUpAndVerify(page, "learning-path");
  await complete(page, course.first_lesson.path);
  await ready(page, list[0].path);
  await expect(page.getByRole("link", { name: "Continue path" })).toHaveAttribute("href", firstCourse.path);
  await expect(page.locator("[data-testid='course-card'] .progress-ring").first()).toBeVisible();
  await ready(page, "/me/learning");
  await expect(page.getByTestId("learning-paths").getByRole("link", { name: "Continue path" })).toBeVisible();
});

test("the catalog offers Most watched", async ({ page }) => {
  await ready(page, "/courses?sort=most_watched");
  await expect(page.getByLabel("Sort by").first()).toHaveValue("most_watched");
  await expect(page.getByTestId("course-card").first()).toBeVisible();
});

for (const [name, path] of [
  ["English", "/me/learning"],
  ["Hindi", "/hi/me/learning"],
] as const) {
  test(`My Learning passes axe (${name})`, async ({ page }) => {
    await signUpAndVerify(page, "learning-axe");
    await complete(page);
    await ready(page, path);
    await expect(page.getByTestId("learning-in-progress").getByTestId("course-card").first()).toBeVisible();
    for (const theme of ["light", "dark"]) {
      await page.evaluate((value) => {
        document.documentElement.classList.remove("light", "dark");
        document.documentElement.classList.add(value);
      }, theme);
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
      const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(serious.map((v) => `${v.id}: ${v.nodes[0]?.target}`)).toEqual([]);
    }
  });
}
