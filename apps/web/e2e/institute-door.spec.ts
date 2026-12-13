// Slice 026c · The Shreeji Tutorials page is the door of the institute service: the joining slip and one's own place
// one tap from /institute, at 360 px, in both languages, and every old address of the service lands in one hop.
// Register appears only while the brand's own centre takes registrations; setu.spec.ts turns that on and walks it.
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { ready, signUpAndVerify } from "./helpers/account";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");
test.use({ viewport: { width: 360, height: 780 } });

async function checked(page: Page, where: string) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, where).toEqual([]);
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(wide, `${where} at 360 px`).toBeLessThanOrEqual(0);
}

for (const [prefix, words] of [
  ["", en],
  ["/hi", hi],
] as const) {
  test(`the door on /institute${prefix ? " in Hindi" : ""}`, async ({ page }) => {
    await ready(page, `${prefix}/institute`);
    const door = page.locator("[data-institute-door]");
    await expect(door.getByRole("heading", { name: words.institute.door.title })).toBeVisible();
    await checked(page, `${prefix}/institute`);

    await door.getByRole("link", { name: words.institute.door.slip }).click();
    await expect(page).toHaveURL(new RegExp(`${prefix}/institute/join$`));

    await ready(page, `${prefix}/institute`);
    await door.getByRole("link", { name: words.institute.door.mine }).click();
    await expect(page).toHaveURL(new RegExp(`/auth/login\\?next=${encodeURIComponent(`${prefix}/institute/work`)}`));
  });
}

test("signed in, My Shreeji Tutorials is one tap from the door", async ({ page }) => {
  await signUpAndVerify(page, "door", "Door Visitor");
  await ready(page, "/institute");
  await page.locator("[data-institute-door]").getByRole("link", { name: en.institute.door.mine }).click();
  await expect(page).toHaveURL(/\/institute\/work$/);
  await expect(page.getByRole("heading", { name: en.setu.title, exact: true })).toBeVisible();
  await checked(page, "/institute/work");
});

test("old addresses land in one hop, query kept", async ({ request }) => {
  for (const [old, now] of [
    ["/setu", "/institute/work"],
    ["/setu/join/ABCD-EFGH", "/institute/join/ABCD-EFGH"],
    ["/hi/setu/apply", "/hi/institute/apply"],
    ["/setu/some-place/students?q=7", "/institute/work/some-place/students?q=7"],
    ["/vidya-setu", "/institute/for-institutes"],
    ["/institutes/some-place", "/institute/some-place"],
  ] as const) {
    const answer = await request.get(old, { maxRedirects: 0 });
    expect(answer.status(), old).toBe(308);
    const location = new URL(answer.headers().location!, "http://x");
    expect(location.pathname + location.search, old).toBe(now);
  }
});
