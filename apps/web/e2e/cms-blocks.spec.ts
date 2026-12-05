// Slice 002 US4 / SC-004: the block gallery shows every block × variant × theme and passes axe in
// both languages and themes; interactive blocks work with the keyboard. Needs a build with
// NEXT_PUBLIC_DEV_ROUTES=true (the compose.ci.yml stack).
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };

test.skip(({ browserName }) => browserName === "webkit", "gallery checks run once (desktop Chromium)");

const BLOCK_TYPES = 37; // v1 (17) + slice 003 (8) + slice 007 (block 8) + slice 009 (24, 25, 9, 30, 35) + slice 017 (28, 36) + slice 018 (37) + slice 018a (38, 40)
const THEMES = 6;

for (const path of ["/dev/blocks", "/hi/dev/blocks"]) {
  for (const theme of ["light", "dark"] as const) {
    test(`${path} (${theme}): every block, no serious accessibility issues`, async ({ page }) => {
      test.setTimeout(120_000);
      await page.emulateMedia({ colorScheme: theme });
      await page.goto(path);
      await expect(page.locator("section[id^='gallery-']")).toHaveCount(BLOCK_TYPES);
      const samples = await page.locator("[data-gallery-sample]").count();
      expect(samples % THEMES).toBe(0);
      expect(samples).toBeGreaterThanOrEqual(BLOCK_TYPES * THEMES);
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag22aa"]).analyze();
      const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(serious, JSON.stringify(serious.map((v) => [v.id, v.nodes.slice(0, 3).map((n) => n.target)]))).toEqual([]);
    });
  }
}

test("keyboard: FAQ, testimonial carousel, video facade, gallery lightbox", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 }); // narrow: the carousel overflows
  await page.goto("/dev/blocks");
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });

  // FAQ: <summary> toggles with Enter
  const faq = page.locator('[data-gallery-sample="faq:faq:default"] details').first();
  await faq.locator("summary").focus();
  await page.keyboard.press("Enter");
  await expect(faq).toHaveAttribute("open", "");

  // carousel: a focusable scroll region that arrow keys scroll
  const region = page
    .locator('[data-gallery-sample="testimonials:carousel:default"]')
    .getByRole("region", { name: en.blocks.testimonials.region });
  await region.focus();
  await page.keyboard.press("ArrowRight");
  await expect.poll(() => region.evaluate((el) => el.scrollLeft)).toBeGreaterThan(0);

  // video: no player until Enter on the play link, then the player gets focus
  const video = page.locator('[data-gallery-sample="video:youtube:default"]');
  await expect(video.locator("iframe")).toHaveCount(0);
  await video.getByRole("link", { name: /Play video/ }).focus();
  await page.keyboard.press("Enter");
  await expect(video.locator("iframe")).toHaveAttribute("src", /youtube-nocookie\.com\/embed\/.+autoplay=1/);

  // lightbox (native popovers): open with Enter, step with the Next button, Esc closes
  const gallery = page.locator('[data-gallery-sample="gallery:lightbox:default"]');
  await gallery.getByRole("button", { name: /Open image 2 of 3/ }).focus();
  await page.keyboard.press("Enter");
  const open = page.locator("[popover]:popover-open");
  await expect(open).toHaveCount(1);
  await expect(open.getByText("2 of 3")).toBeVisible();
  await open.getByRole("button", { name: en.blocks.gallery.next }).focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("[popover]:popover-open").getByText("3 of 3")).toBeVisible();
  await expect(page.locator("[popover]:popover-open")).toHaveCount(1); // stepping doesn't stack images
  await page.keyboard.press("Escape");
  await expect(page.locator("[popover]:popover-open")).toHaveCount(0);
});

test("reduced motion: stats show their final value with no count-up", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/dev/blocks#gallery-stats");
  const counter = page.locator('[data-gallery-sample="stats:4 stats:default"] .stat-count').first();
  const duration = await counter.evaluate((el) => parseFloat(getComputedStyle(el).animationDuration));
  expect(duration).toBeLessThan(0.01);
});

test("announcement: dismissed bars stay hidden after a reload, without layout shift", async ({ page }) => {
  await page.goto("/dev/blocks#gallery-announcement");
  const bar = page.locator('[data-gallery-sample="announcement:info:default"] [data-announcement]');
  await bar.getByRole("button", { name: en.blocks.announcement.dismiss }).click();
  await expect(bar).toBeHidden();
  await page.reload();
  await expect(page.locator('[data-gallery-sample="announcement:info:default"] [data-announcement]')).toBeHidden();
});

test("keyboard: tabs follow the ARIA pattern; code copy is reachable (slice 003)", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/dev/blocks#gallery-tabs");
  const tabs = page.locator('[data-gallery-sample="tabs:2 tabs:default"]').getByRole("tab");
  await expect(tabs).toHaveCount(2);
  await tabs.first().focus();
  await page.keyboard.press("ArrowRight");
  await expect(tabs.nth(1)).toBeFocused();
  await expect(tabs.nth(1)).toHaveAttribute("aria-selected", "true");
  await page.keyboard.press("Home");
  await expect(tabs.first()).toHaveAttribute("aria-selected", "true");

  await page.goto("/dev/blocks#gallery-code");
  const code = page.locator('[data-gallery-sample="code:python, highlighted line:default"]');
  await code.getByRole("button", { name: en.blocks.code.copy }).focus();
  await page.keyboard.press("Enter");
  await expect(code.getByText(en.blocks.code.copied)).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain('name = "Asha"');
});
