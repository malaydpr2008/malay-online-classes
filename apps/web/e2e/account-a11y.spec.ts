// SC-005: signed-in account screens have no serious axe violations in both languages and themes
// (needs the full stack: API + Mailpit).
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { ready, signUpAndVerify } from "./helpers/account";

test.skip(({ browserName }) => browserName === "webkit", "runs once (desktop Chromium)");

async function expectNoSeriousViolations(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(serious, JSON.stringify(serious.map((v) => [v.id, v.nodes.map((n) => n.target)]))).toEqual([]);
}

test("account screens: en/hi × light/dark", async ({ browser, page }) => {
  test.setTimeout(120_000);
  await signUpAndVerify(page, "a11y");
  const storageState = await page.context().storageState();

  for (const theme of ["light", "dark"] as const) {
    const context = await browser.newContext({ colorScheme: theme, storageState });
    const themed = await context.newPage();
    for (const prefix of ["", "/hi"]) {
      for (const path of ["/me", "/me/security", "/me/privacy", "/me/learning"]) {
        await test.step(`${prefix}${path} (${theme})`, async () => {
          await ready(themed, `${prefix}${path}`);
          await expect(themed.getByRole("heading", { level: 1 })).toBeVisible();
          await themed.getByRole("heading", { level: 2 }).first().waitFor();
          await expectNoSeriousViolations(themed);
        });
      }
    }
    await context.close();
  }

  // the 2FA setup view (QR code, key, code field)
  await ready(page, "/me/security");
  await page.getByRole("button", { name: en.me.security.setUp }).click();
  await expect(page.getByRole("img", { name: en.me.security.qrAlt })).toBeVisible();
  await expectNoSeriousViolations(page);
});
