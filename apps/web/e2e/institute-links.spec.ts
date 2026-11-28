// Slice 016 US3: every link to Shreeji Tutorials hides itself while /institute is a draft (research R1), and the
// phone Menu leads with Shreeji Tutorials and Donate (research R6). Publishing and unpublishing are covered by the
// API tests (institute/tests/test_page.py), so parallel E2E never races on shared state.
import { expect, type Page, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };

const SHREEJI = /Shreeji Tutorials|श्रीजी ट्यूटोरियल्स/;

async function gotoReady(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

for (const path of ["/", "/hi"]) {
  test(`${path}: no link to the draft institute page in the header, hero, band or footer`, async ({ page }) => {
    await page.goto(path);
    await expect(page.locator('a[href$="/institute"]')).toHaveCount(0);
    await expect(page.getByRole("banner").getByRole("link", { name: SHREEJI })).toHaveCount(0);
    await expect(page.locator('[data-block="hero"]').getByRole("link", { name: SHREEJI })).toHaveCount(0);
  });
}

test("/institute is the branded not-found page while it is a draft", async ({ page }) => {
  for (const path of ["/institute", "/hi/institute"]) {
    const response = await page.goto(path);
    expect(response?.status(), path).toBe(404);
    await expect(page.getByTestId("not-found")).toBeVisible();
  }
});

test("phone: the Menu leads with Donate (Shreeji Tutorials joins it once live); the tab bar is unchanged", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await gotoReady(page, "/");
  const tabBar = page.getByRole("navigation", { name: en.nav.tabBarLabel });
  await expect(tabBar.getByRole("link")).toHaveText([en.nav.home, en.nav.courses, en.nav.answers, en.nav.myLearning]);
  await expect(tabBar.getByRole("button", { name: en.common.menu })).toBeVisible();

  await tabBar.getByRole("button", { name: en.common.menu }).click();
  const menu = page.getByRole("dialog", { name: en.common.menu });
  await expect(menu).toBeVisible();
  const links = menu.getByRole("navigation", { name: en.nav.primaryLabel }).getByRole("link");
  await expect(links.first()).toHaveText(en.nav.donate);
  await expect(menu.getByRole("link", { name: SHREEJI })).toHaveCount(0);
});
