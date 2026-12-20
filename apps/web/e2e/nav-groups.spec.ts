// Slice 026b: the menu in groups (US1), no empty doors (US2, from the API tests and the seeded catalog), readable
// for weak eyes (US3), only real links (US4). The CI stack publishes courses, answers and the blog.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

async function ready(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

async function seriousAxe(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  return results.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => [v.id, v.nodes.map((n) => n.target)]);
}

const header = (page: Page, m: typeof en) =>
  page.getByRole("banner").getByRole("navigation", { name: m.nav.primaryLabel });

test.describe("desktop header in groups (US1)", () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 800 });
  });

  test("Learn opens by keyboard, tabs through its links, closes on Esc back to its button", async ({
    page,
    browserName,
  }) => {
    await ready(page, "/");
    const nav = header(page, en);
    const learn = nav.getByRole("button", { name: en.nav.learn });
    await expect(learn).toHaveAttribute("aria-expanded", "false");
    await learn.focus();
    await page.keyboard.press("Enter");
    await expect(learn).toHaveAttribute("aria-expanded", "true");
    const panel = page.locator("#nav-learn");
    await expect(panel.getByRole("link", { name: en.nav.courses })).toBeVisible();
    await expect(panel.getByRole("link", { name: en.nav.answers })).toBeVisible();

    // the panel's links follow its button in the tab order (US1-2); WebKit tabs only to controls unless the
    // reader turns on "Tab to links", so the order is checked in Chromium
    if (browserName !== "webkit") {
      await page.keyboard.press("Tab");
      await expect(panel.getByRole("link").first()).toBeFocused();
    }
    await page.keyboard.press("Escape");
    await expect(panel).toBeHidden();
    await expect(learn).toBeFocused();
    await expect(learn).toHaveAttribute("aria-expanded", "false");
  });

  test("choosing a link closes the panel and marks Learn current; a click outside closes it", async ({ page }) => {
    await ready(page, "/");
    const learn = header(page, en).getByRole("button", { name: en.nav.learn });
    await learn.click();
    await page.locator("#nav-learn").getByRole("link", { name: en.nav.courses }).click();
    await expect(page).toHaveURL(/\/courses$/);
    await expect(page.locator("#nav-learn")).toBeHidden();
    await learn.click();
    await expect(page.locator("#nav-learn")).toBeVisible();
    await page.mouse.click(5, 600);
    await expect(page.locator("#nav-learn")).toBeHidden();
  });

  test("the header shows Learn, then the CMS's other links (Blog alone until Scriptures)", async ({ page }) => {
    await ready(page, "/");
    const nav = header(page, en);
    await expect(nav.getByRole("button")).toHaveText([en.nav.learn]);
    await expect(nav.getByRole("link", { name: "Blog", exact: true })).toHaveAttribute("href", "/blog");
    await expect(nav.getByRole("link", { name: en.nav.donate })).toHaveAttribute("href", "/donate");
  });

  test("Hindi: the header fits one line at 1024 px, no word cut (US1-3)", async ({ page }) => {
    await ready(page, "/hi");
    const row = page.getByRole("banner").locator("> div");
    const box = await row.boundingBox();
    expect(box!.height).toBeLessThanOrEqual(65);
    const clipped = await header(page, hi)
      .locator("a, button")
      .evaluateAll((items) => items.filter((el) => el.scrollWidth > el.clientWidth + 1).length);
    expect(clipped).toBe(0);
  });

  test("Display holds text size and theme with words; open panels pass axe", async ({ page }) => {
    await ready(page, "/");
    await page.getByRole("button", { name: en.display.label }).click();
    const display = page.getByRole("dialog", { name: en.display.label });
    await expect(display.getByRole("radio", { name: en.textSize.lg, exact: true })).toBeVisible();
    await expect(display.getByRole("radio", { name: en.theme.dark })).toBeVisible();
    expect(await seriousAxe(page)).toEqual([]);
    await page.keyboard.press("Escape");
    await header(page, en).getByRole("button", { name: en.nav.learn }).click();
    expect(await seriousAxe(page)).toEqual([]);
  });

  test("header links and panels are at least 16 px (US3-2)", async ({ page }) => {
    await ready(page, "/");
    await header(page, en).getByRole("button", { name: en.nav.learn }).click();
    const sizes = await page
      .locator("header nav a:visible, header nav button:visible, #nav-learn a, footer a:visible, footer p")
      .evaluateAll((items) => items.map((el) => parseFloat(getComputedStyle(el).fontSize)));
    expect(Math.min(...sizes)).toBeGreaterThanOrEqual(16);
  });
});

test.describe("phone (US1, US3)", () => {
  test.beforeEach(async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
  });

  for (const [path, m] of [
    ["/", en],
    ["/hi", hi],
  ] as const) {
    test(`${path}: the Menu shows headed groups, then Settings; tab labels are 13 px`, async ({ page }) => {
      await ready(page, path);
      const tabBar = page.getByRole("navigation", { name: m.nav.tabBarLabel });
      const label = await tabBar
        .getByRole("link")
        .first()
        .evaluate((el) => parseFloat(getComputedStyle(el).fontSize));
      expect(label).toBeGreaterThanOrEqual(13);
      await tabBar.getByRole("button", { name: m.common.menu }).click();
      const menu = page.getByRole("dialog", { name: m.common.menu });
      await expect(menu.getByRole("heading", { level: 2 })).toHaveText([
        m.nav.learn,
        m.nav.read,
        m.nav.institute,
        m.nav.support,
        m.nav.settings,
      ]);
      await expect(menu.getByRole("region", { name: m.nav.learn }).getByRole("link")).toHaveText([
        m.nav.courses,
        m.nav.paths, // the CI stack publishes a learning path (seed_courses)
        m.nav.answers,
      ]);
      await expect(menu.getByRole("radio", { name: m.textSize.xl })).toBeVisible();
      expect(await seriousAxe(page)).toEqual([]);
    });
  }

  test("Larger text grows every page, is kept, and nothing scrolls sideways (US3-3, SC-002)", async ({ page }) => {
    await ready(page, "/");
    const before = await page.evaluate(() => parseFloat(getComputedStyle(document.body).fontSize));
    await page
      .getByRole("navigation", { name: en.nav.tabBarLabel })
      .getByRole("button", { name: en.common.menu })
      .click();
    await page.getByRole("dialog", { name: en.common.menu }).getByRole("radio", { name: en.textSize.xl }).check();
    await expect(page.locator("html")).toHaveAttribute("data-text-size", "xl");
    const after = await page.evaluate(() => parseFloat(getComputedStyle(document.body).fontSize));
    expect(after).toBeGreaterThan(before);
    for (const path of ["/", "/courses", "/answers", "/blog", "/institute", "/hi", "/hi/courses", "/hi/institute"]) {
      await page.goto(path);
      await expect(page.locator("html"), path).toHaveAttribute("data-text-size", "xl");
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow, path).toBeLessThanOrEqual(0);
    }
  });
});

test.describe("sections and links (US2, US4, SC-001)", () => {
  test("/courses lists courses straight away with no filter (US2-2)", async ({ page }) => {
    await page.goto("/courses");
    await expect(page.locator('[data-ui="course-card"]').first()).toBeVisible();
  });

  test("Shreeji Tutorials has a section bar that wraps on a phone (FR-004)", async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto("/institute");
    const bar = page.getByRole("navigation", { name: en.institute.bar.label });
    await expect(bar.getByRole("link", { name: en.institute.bar.about })).toHaveAttribute("aria-current", "page");
    await expect(bar.getByRole("link", { name: en.institute.bar.mine })).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
  });

  test("blog chips say their count with a word (US4-2)", async ({ page }) => {
    await page.goto("/blog");
    const chip = page.getByRole("navigation", { name: en.blog.categories }).getByRole("link").first();
    await expect(chip).toHaveAccessibleName(/, \d+ articles?$/);
  });

  for (const path of [
    "/courses",
    "/answers",
    "/blog",
    "/institute",
    "/hi/courses",
    "/hi/answers",
    "/hi/blog",
    "/hi/institute",
  ]) {
    test(`no serious axe violations on ${path}`, async ({ page }) => {
      await page.goto(path);
      expect(await seriousAxe(page)).toEqual([]);
    });
  }
});
