// Slice 016 US1: the home page introduces Shreeji Tutorials in one accent band, with a working "WhatsApp us".
// Needs the CI stack's seeded site (`seed_cms`: partner record, two teachers, /institute live since slice 017).
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "./helpers/test";

const BAND = ["heading", "stats", "instructor_spotlight", "cta_banner"];
const WHATSAPP = /^https:\/\/wa\.me\/919468739118\?text=/;

const TEXT = {
  "/": {
    label: "Our partner institute",
    name: "Shreeji Tutorials",
    batches: "New batches from April 2027",
    whatsapp: "WhatsApp us",
    see: "See Shreeji Tutorials",
    numbers: ["25", "1000+", "100%"],
  },
  "/hi": {
    label: "हमारा सहयोगी संस्थान",
    name: "श्रीजी ट्यूटोरियल्स",
    batches: "नए बैच अप्रैल 2027 से शुरू होंगे",
    whatsapp: "WhatsApp पर संदेश भेजें",
    see: "श्रीजी ट्यूटोरियल्स देखें",
    numbers: ["25", "1000+", "100%"],
  },
} as const;

/** The four sections of the band: the accent sections right after the featured courses. */
function band(page: Page) {
  return page.locator('main section[data-block][data-theme="accent"]');
}

for (const path of ["/", "/hi"] as const) {
  const t = TEXT[path];

  test(`home ${path}: the Shreeji Tutorials band follows the featured courses and the blog row`, async ({ page }) => {
    await page.goto(path);
    const types = await page
      .locator("main section[data-block]")
      .evaluateAll((els) => els.map((el) => `${el.getAttribute("data-block")}:${el.getAttribute("data-theme")}`));
    const start = types.indexOf("heading:accent");
    expect(types.slice(start - 2, start)).toEqual(["course_carousel:default", "article_list:default"]); // 018
    expect(types.slice(start, start + 4)).toEqual(BAND.map((type) => `${type}:accent`));

    const sections = band(page);
    await expect(sections.nth(0)).toContainText(t.label);
    await expect(sections.nth(0).getByRole("heading", { level: 2 })).toHaveText(t.name);
    for (const number of t.numbers) {
      await expect(sections.nth(1).locator("dd .sr-only", { hasText: number })).toHaveCount(1);
    }
    await expect(sections.nth(2).getByRole("heading", { level: 3 })).toHaveText(["Padmja Dixit", "Malay Dixit"]);
    await expect(sections.nth(3).getByRole("heading", { level: 2 })).toHaveText(t.batches);

    const whatsapp = sections.nth(3).getByRole("link", { name: t.whatsapp });
    await expect(whatsapp).toHaveAttribute("href", WHATSAPP);
    // the seed publishes /institute (slice 017): the band links to it
    await expect(sections.nth(3).getByRole("link", { name: t.see })).toHaveAttribute(
      "href",
      path === "/" ? "/institute" : "/hi/institute",
    );
  });

  test(`home ${path} on a phone: band near the top, no sideways scroll, big buttons`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    await page.goto(path);
    const top = await band(page)
      .first()
      .evaluate((el) => el.getBoundingClientRect().top + window.scrollY);
    expect(top).toBeLessThan(5 * 740);
    const fits = await page.evaluate(
      () => document.documentElement.scrollWidth <= document.documentElement.clientWidth,
    );
    expect(fits).toBe(true);
    const heights = await band(page)
      .locator("a")
      .evaluateAll((els) => els.map((el) => el.getBoundingClientRect().height));
    expect(heights.length).toBeGreaterThan(0);
    for (const height of heights) expect(height).toBeGreaterThanOrEqual(44);
  });

  for (const theme of ["light", "dark"] as const) {
    test(`home ${path} band (${theme}): no serious accessibility issues`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: theme });
      await page.goto(path);
      const results = await new AxeBuilder({ page })
        .include('main section[data-theme="accent"]')
        .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
        .analyze();
      const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(serious, JSON.stringify(serious.map((v) => [v.id, v.nodes.map((n) => n.target)]))).toEqual([]);
    });
  }
}
