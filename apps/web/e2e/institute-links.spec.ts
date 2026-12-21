// Slice 016 US3 + 017 US2: once the seed publishes /institute, every link to it shows (header, hero, band, footer)
// and the phone Menu has it under its own heading (026b; was: leads the Menu, 016 research R6). Hiding while the page is not live
// is covered by the API tests (institute/tests/test_page.py), so parallel E2E never races on shared state.
import { expect, type Page, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };

const SHREEJI = /Shreeji Tutorials|श्रीजी ट्यूटोरियल्स/;

async function gotoReady(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

for (const [path, target] of [
  ["/", "/institute"],
  ["/hi", "/hi/institute"],
] as const) {
  test(`${path}: the header, hero, band and footer link to the live institute page`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto(path);
    await expect(page.getByRole("banner").getByRole("link", { name: SHREEJI })).toHaveAttribute("href", target);
    await expect(page.locator('[data-block="hero"]').locator(`a[href="${target}"]`)).toHaveCount(1);
    await expect(page.locator('main section[data-theme="accent"]').locator(`a[href="${target}"]`)).toHaveCount(1);
    await expect(page.getByRole("contentinfo").locator(`a[href="${target}"]`).first()).toBeVisible();
  });
}

test("/institute and its gallery answer in both languages", async ({ page }) => {
  // the CI stack publishes a generated gallery sample (seed_cms --gallery-sample); a draft gallery's 404 is
  // covered by the API tests (institute/tests/test_setup_publish.py)
  for (const path of ["/institute", "/hi/institute", "/institute/gallery", "/hi/institute/gallery"]) {
    const response = await page.goto(path);
    expect(response?.status(), path).toBe(200);
  }
});

test("phone: the Menu lists Shreeji Tutorials under its own heading; the tab bar is unchanged", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await gotoReady(page, "/");
  const tabBar = page.getByRole("navigation", { name: en.nav.tabBarLabel });
  await expect(tabBar.getByRole("link")).toHaveText([en.nav.home, en.nav.courses, en.nav.answers, en.nav.myLearning]);
  await expect(tabBar.getByRole("button", { name: en.common.menu })).toBeVisible();

  await tabBar.getByRole("button", { name: en.common.menu }).click();
  const menu = page.getByRole("dialog", { name: en.common.menu });
  await expect(menu).toBeVisible();
  // 026b: headed groups (Learn, Read, Shreeji Tutorials, Support us) replace the 016 order
  await expect(menu.getByRole("region", { name: en.nav.institute }).getByRole("link").first()).toHaveText(SHREEJI);
  await expect(menu.getByRole("region", { name: en.nav.support }).getByRole("link")).toHaveText(en.nav.donate);
});
