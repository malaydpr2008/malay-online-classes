// Slice 002 US1: the home page is composed in the CMS (seeded by `seed_cms`), in English and Hindi.
// Needs the API (compose.ci.yml stack in CI). Text checks avoid the hero headline, which
// cms-publish.spec.ts edits temporarily.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "./helpers/test";

// The default composition (slice 016 contracts/home-composition.md). Sections of blocks with nothing to show
// (no paths chosen, no testimonials) stay in the document but are hidden by CSS. qa_highlights renders because
// the CI stack seeds Questions (`seed_qa`); upi_donation is the compact donation card (slice 009).
const HOME_BLOCKS = [
  "hero",
  "stats",
  "continue_learning",
  "course_carousel",
  "article_list", // slice 018: the CI stack publishes the blog
  "heading",
  "stats",
  "instructor_spotlight",
  "cta_banner",
  "path_showcase",
  "qa_highlights",
  "testimonials",
  "upi_donation",
  "faq",
];
const DEVANAGARI = /[ऀ-ॿ]/;

test("English home: CMS blocks in order, hero h1, FAQ structured data", async ({ page }) => {
  await page.goto("/");
  const blocks = page.locator("main section[data-block]");
  await expect(blocks).toHaveCount(HOME_BLOCKS.length);
  expect(await blocks.evaluateAll((els) => els.map((el) => el.getAttribute("data-block")))).toEqual(HOME_BLOCKS);
  await expect(page.locator('[data-block="hero"] h1')).toBeVisible();
  await expect(page.getByRole("link", { name: /Browse free courses/ })).toHaveAttribute("href", "/courses");

  // the FAQ block's FAQPage, plus the organisation and website (slice 008)
  const scripts = await page.locator('script[type="application/ld+json"]').allTextContents();
  const items = scripts.flatMap((text) => [JSON.parse(text)].flat()) as Record<string, unknown>[];
  const faqData = items.find((item) => item["@type"] === "FAQPage") as { mainEntity: unknown[] };
  expect(faqData.mainEntity.length).toBeGreaterThanOrEqual(3);
  expect(items.map((item) => item["@type"])).toEqual(expect.arrayContaining(["EducationalOrganization", "WebSite"]));

  // native disclosure: the answer opens without JavaScript
  const first = page.locator('[data-block="faq"] details').first();
  await first.locator("summary").click();
  await expect(first).toHaveAttribute("open", "");
});

test("Hindi home: every block in Hindi, Hindi document language and Devanagari font", async ({ page }) => {
  await page.goto("/hi");
  await expect(page.locator("html")).toHaveAttribute("lang", "hi");
  const h1 = page.locator('[data-block="hero"] h1');
  await expect(h1).toHaveText(DEVANAGARI);
  for (const type of ["stats", "heading", "cta_banner", "upi_donation", "faq"]) {
    await expect(page.locator(`[data-block="${type}"] h2, [data-block="${type}"] dt`).first()).toHaveText(DEVANAGARI);
  }
  const fontFamily = await h1.evaluate((el) => getComputedStyle(el).fontFamily);
  expect(fontFamily).toMatch(/Devanagari/i);
  await expect(page.getByRole("link", { name: "मुफ़्त कोर्स देखें" })).toHaveAttribute("href", "/hi/courses");
});

for (const path of ["/", "/hi"]) {
  for (const theme of ["light", "dark"] as const) {
    test(`home ${path} (${theme}): no serious accessibility issues`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: theme });
      await page.goto(path);
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag22aa"]).analyze();
      const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(serious, JSON.stringify(serious.map((v) => [v.id, v.nodes.map((n) => n.target)]))).toEqual([]);
    });
  }
}
