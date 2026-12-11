// Slice 015: the staff workspace. On login an Admin sees what needs them and the site's numbers
// (roadmap acceptance, SC-001), every queue is one click away (SC-005), the menu is grouped by job,
// and the new screens work at phone width and pass axe in both themes (FR-016, SC-009).
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "./helpers/test";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

const HOME = "/cms-admin/";
const COURSES = "/cms-admin/reports/courses/";

async function seriousViolations(page: Page) {
  const results = await new AxeBuilder({ page }).include("#main").analyze();
  return results.violations
    .filter((violation) => violation.impact === "serious" || violation.impact === "critical")
    .map((violation) => `${violation.id}: ${violation.nodes[0]?.html.slice(0, 120)}`);
}

async function openMenuGroup(page: Page, name: string) {
  const sidebar = page.getByRole("navigation", { name: "Main menu" });
  await sidebar.getByRole("button", { name, exact: true }).click();
  return sidebar;
}

test("an Admin sees waiting work and the KPIs on login; each queue is one click away", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin", HOME);
  await expect(page.getByTestId("workspace-dashboard")).toBeVisible();

  // quick actions: one line each, the icon no bigger than its words
  const action = page.getByTestId("quick-page");
  expect((await action.boundingBox())!.height).toBeLessThan(60);
  expect((await action.locator("svg").boundingBox())!.width).toBeLessThan(40);

  // Needs your attention: the seeds leave comments, suggested questions and donation reports waiting
  const attention = page.getByTestId("workspace-attention");
  await expect(attention.getByRole("heading", { name: "Needs your attention" })).toBeVisible();
  for (const kind of ["comments", "questions", "donations"]) {
    const card = attention.getByTestId(`attention-${kind}`);
    await expect(card).toBeVisible();
    expect(Number(await card.locator(".workspace-card__number").textContent())).toBeGreaterThan(0);
  }

  // KPIs without navigation
  const kpis = page.getByTestId("workspace-kpis");
  await expect(kpis.getByTestId("kpi")).toHaveCount(3);
  await expect(kpis.locator(".workspace-card__label", { hasText: "New learners" })).toBeVisible();
  await expect(kpis.locator(".workspace-card__label", { hasText: "Active learners" })).toBeVisible();
  await expect(kpis.locator(".workspace-card__label", { hasText: "Lesson completions" })).toBeVisible();
  await expect(kpis.getByTestId("period-30")).toHaveAttribute("aria-current", "true");
  await expect(kpis.getByText(/not signed in/)).toBeVisible();

  // the chosen period is remembered
  await kpis.getByTestId("period-7").click();
  await expect(page.getByTestId("period-7")).toHaveAttribute("aria-current", "true");
  await page.goto(HOME);
  await expect(page.getByTestId("period-7")).toHaveAttribute("aria-current", "true");

  // one click from the dashboard to a queue
  await page.getByTestId("attention-comments").click();
  await expect(page).toHaveURL(/\/snippets\/engagement\/commentforreview\//);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(/comment/i);

  // branding
  await page.goto(HOME);
  await expect(page).toHaveTitle(/Malay Online Classes/);
  await expect(page.locator("#wagtail-sidebar img.workspace-logo")).toBeVisible();
});

test("the menu is grouped by job, and reports open from it", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin", HOME);
  const sidebar = page.getByRole("navigation", { name: "Main menu" });
  for (const group of ["Content", "Courses", "Community", "Reports", "Settings"]) {
    await expect(sidebar.getByRole("button", { name: group, exact: true })).toBeVisible();
  }
  await expect(sidebar.getByRole("link", { name: "Dashboard" })).toBeVisible();
  await expect(sidebar.getByRole("link", { name: "Donations" })).toBeVisible();

  await openMenuGroup(page, "Community");
  await expect(sidebar.getByRole("link", { name: /Comments to review/ })).toBeVisible();
  await expect(sidebar.getByRole("link", { name: /Suggested questions/ })).toBeVisible();
  await page.keyboard.press("Escape");

  await openMenuGroup(page, "Reports");
  await sidebar.getByRole("link", { name: "Course analytics" }).click();
  await expect(page).toHaveURL(/\/reports\/courses\//);
  await expect(page.getByTestId("analytics-table")).toBeVisible();

  // a course's funnel, and the download
  await page.getByTestId("analytics-row").first().getByRole("link").click();
  await expect(page.getByTestId("funnel-title")).toBeVisible();
  await expect(page.getByTestId("funnel-row").first()).toBeVisible();
  await page.goto(COURSES);
  const download = page.waitForEvent("download");
  await page.getByTestId("analytics-download").click();
  expect((await download).suggestedFilename()).toMatch(/^course-analytics-30\.csv$/);
});

test("a Reviewer sees their queues and no numbers, reports or settings", async ({ page }) => {
  await staffWithTwoFactor(page, "Reviewer", HOME);
  await expect(page.getByTestId("workspace-attention")).toBeVisible();
  await expect(page.getByTestId("attention-comments")).toBeVisible();
  await expect(page.getByTestId("attention-donations")).toHaveCount(0);
  await expect(page.getByTestId("workspace-kpis")).toHaveCount(0);
  await expect(page.getByTestId("workspace-checklist")).toHaveCount(0);

  const sidebar = page.getByRole("navigation", { name: "Main menu" });
  await expect(sidebar.getByRole("button", { name: "Community", exact: true })).toBeVisible();
  await expect(sidebar.getByRole("button", { name: "Settings", exact: true })).toHaveCount(0);
  await expect(sidebar.getByRole("link", { name: "Donations" })).toHaveCount(0);

  for (const path of [COURSES, "/cms-admin/reports/learners/", "/cms-admin/reports/audit/"]) {
    await page.goto(path);
    await expect(page.getByTestId("analytics-table")).toHaveCount(0);
    await expect(page.getByTestId("learners-search")).toHaveCount(0);
    await expect(page.getByTestId("audit-filter")).toHaveCount(0);
  }
});

test("Learners and Audit: an Admin's look-up is recorded", async ({ page }) => {
  const { email } = await staffWithTwoFactor(page, "Admin", "/cms-admin/reports/learners/");
  await page.getByLabel("Name or email").fill(email);
  await page.getByTestId("learners-search").getByRole("button", { name: "Search" }).click();
  await page.getByTestId("learners-table").getByRole("link").first().click();
  await expect(page.getByTestId("learner-facts")).toContainText(email);
  await expect(page.getByText(/private to them/)).toBeVisible();

  await page.goto("/cms-admin/reports/audit/?kind=lookups");
  await expect(page.getByTestId("audit-table")).toContainText("Learner looked up");
  await expect(page.getByTestId("audit-table")).toContainText(email);
});

test("the dashboard and reports are accessible in both themes and fit a phone", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin", HOME);
  for (const theme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: theme });
    for (const path of [HOME, COURSES, "/cms-admin/reports/learners/", "/cms-admin/reports/audit/"]) {
      await page.goto(path);
      await expect(page.locator("#main")).toBeVisible();
      expect(await seriousViolations(page), `${theme} ${path}`).toEqual([]);
    }
  }

  await page.emulateMedia({ colorScheme: "light" });
  await page.setViewportSize({ width: 360, height: 780 });
  for (const path of [HOME, COURSES]) {
    await page.goto(path);
    await expect(page.locator("#main")).toBeVisible();
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow, `${path} scrolls sideways`).toBeLessThanOrEqual(0);
  }

  // keyboard: the first attention card can be reached and opened without a mouse
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto(HOME);
  await page.getByTestId("attention-comments").focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/commentforreview/);
});
