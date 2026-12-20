// US2 smoke tests — contracts/web-routes.md, spec.md US2 scenarios 1–6.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

const isMobile = (page: Page) => (page.viewportSize()?.width ?? 1280) <= 768;

/** Wait until React has hydrated, so clicks reach their handlers. */
async function gotoReady(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

test.describe("locales", () => {
  test("English is the default with no prefix", async ({ page }) => {
    const response = await page.goto("/");
    expect(response?.status()).toBe(200);
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    // the home page comes from the CMS (cms-home.spec.ts checks its content; the publish test edits it)
    await expect(page.locator('[data-block="hero"]').getByRole("heading", { level: 1 })).toBeVisible();
  });

  test("Hindi renders under /hi with Devanagari text", async ({ page }) => {
    await page.goto("/hi");
    await expect(page.locator("html")).toHaveAttribute("lang", "hi");
    await expect(page.locator('[data-block="hero"]').getByRole("heading", { level: 1 })).toHaveText(/[ऀ-ॿ]/);
    await expect(page.getByText(hi.common.skipToContent)).toBeAttached();
  });

  test("pages declare hreflang alternates", async ({ page }) => {
    await page.goto("/courses");
    await expect(page.locator('link[rel="alternate"][hreflang="hi"]')).toHaveAttribute("href", /\/hi\/courses$/);
    await expect(page.locator('link[rel="alternate"][hreflang="en"]')).toHaveAttribute("href", /\/courses$/);
    await expect(page.locator('link[rel="alternate"][hreflang="x-default"]')).toBeAttached();
  });

  test("language toggle keeps the path, remembers the choice, and only / redirects", async ({ page, context }) => {
    await gotoReady(page, "/courses");
    if (isMobile(page)) {
      await page.getByRole("button", { name: en.common.menu }).click();
    }
    await page.getByRole("link", { name: en.language.switchTo }).first().click();
    await expect(page).toHaveURL(/\/hi\/courses$/);
    await expect(page.locator("html")).toHaveAttribute("lang", "hi");

    const cookie = (await context.cookies()).find((c) => c.name === "NEXT_LOCALE");
    expect(cookie?.value).toBe("hi");

    await page.goto("/");
    await expect(page).toHaveURL(/\/hi$/);

    // deep links are never redirected by the remembered choice
    await page.goto("/donate");
    await expect(page).toHaveURL(/\/donate$/);
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
  });

  test("Accept-Language hi sends a first visit of / to /hi", async ({ browser }) => {
    const context = await browser.newContext({ locale: "hi-IN" });
    const page = await context.newPage();
    await page.goto("/");
    await expect(page).toHaveURL(/\/hi$/);
    await context.close();
  });
});

test.describe("theme", () => {
  test("follows a dark system preference from the first paint", async ({ browser }) => {
    const context = await browser.newContext({ colorScheme: "dark" });
    const page = await context.newPage();
    await page.goto("/", { waitUntil: "commit" });
    await page.waitForSelector("body");
    await expect(page.locator("html")).toHaveClass(/\bdark\b/);
    await context.close();
  });

  test("a manual choice persists across reloads", async ({ browser }) => {
    const context = await browser.newContext({ colorScheme: "dark" });
    const page = await context.newPage();
    await gotoReady(page, "/");
    // the theme lives in the phone Menu's Settings and the desktop Display panel (026b)
    if (isMobile(page)) {
      await page.getByRole("button", { name: en.common.menu }).click();
    } else {
      await page.getByRole("button", { name: en.display.label }).click();
    }
    await page.getByRole("radio", { name: en.theme.light }).first().check();
    await expect(page.locator("html")).not.toHaveClass(/\bdark\b/);
    await page.reload();
    await expect(page.locator("html")).not.toHaveClass(/\bdark\b/);
    await context.close();
  });
});

test.describe("layout & accessibility", () => {
  test("mobile shows the tab bar without horizontal scroll or covered content", async ({ page }) => {
    test.skip(!isMobile(page), "mobile only");
    await page.goto("/");
    const tabBar = page.getByRole("navigation", { name: en.nav.tabBarLabel });
    await expect(tabBar).toBeVisible();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
    // scrolled to the very end, the last thing in the footer ends above the tab bar (016a FR-010)
    const [barTop, lastBottom] = await page.evaluate(() => {
      window.scrollTo(0, document.documentElement.scrollHeight);
      const bar = document.querySelector('[data-testid="mobile-tab-bar"]') as HTMLElement;
      const items = document.querySelectorAll("footer a, footer p");
      const last = items[items.length - 1] as HTMLElement;
      return [bar.getBoundingClientRect().top, last.getBoundingClientRect().bottom];
    });
    expect(lastBottom).toBeLessThanOrEqual(barTop);
    for (const item of await tabBar.getByRole("link").all()) {
      const box = await item.boundingBox();
      expect(box!.height).toBeGreaterThanOrEqual(44);
    }
  });

  test("desktop hides the tab bar", async ({ page }) => {
    test.skip(isMobile(page), "desktop only");
    await page.goto("/");
    await expect(page.getByRole("navigation", { name: en.nav.tabBarLabel })).toBeHidden();
  });

  test("skip link is the first keyboard stop and has a visible focus ring", async ({ page }) => {
    test.skip(isMobile(page), "keyboard flow is checked on desktop");
    await page.goto("/");
    await page.keyboard.press("Tab");
    const focused = page.locator(":focus");
    await expect(focused).toHaveText(en.common.skipToContent);
    await expect(focused).toBeVisible();
    const outline = await focused.evaluate((el) => getComputedStyle(el).outlineStyle);
    expect(outline).not.toBe("none");
  });

  for (const [path, theme] of [
    ["/", "light"],
    ["/", "dark"],
    ["/hi", "light"],
    ["/hi", "dark"],
  ] as const) {
    test(`no serious axe violations on ${path} (${theme})`, async ({ browser }) => {
      const context = await browser.newContext({ colorScheme: theme });
      const page = await context.newPage();
      await page.goto(path);
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
      const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(
        serious,
        JSON.stringify(
          serious.map((v) => [v.id, v.nodes.map((n) => n.target)]),
          null,
          1,
        ),
      ).toEqual([]);
      await context.close();
    });
  }
});

test.describe("routes", () => {
  // No section is "coming soon" any more: /institute left that list in slice 016 and is a CMS page (live since
  // slice 017; institute-links.spec.ts).
  test("unknown paths return a branded 404", async ({ page }) => {
    for (const path of ["/random-xyz", "/hi/random-xyz", "/fr/courses"]) {
      const response = await page.goto(path);
      expect(response?.status(), path).toBe(404);
      await expect(page.getByTestId("not-found")).toBeVisible();
    }
  });
});
