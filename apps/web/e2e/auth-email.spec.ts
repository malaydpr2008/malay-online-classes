// US1: email sign-up with code, sign-in/out, reset (needs the full stack: API + Mailpit).
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { uniqueEmail, waitForCode, waitForEmail } from "./helpers/mailpit";

const PASSWORD = "Strong-pass-2026!";
const isMobile = (page: Page) => (page.viewportSize()?.width ?? 1280) <= 768;

async function ready(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

async function signUp(page: Page, email: string, name = "Asha Verma", m = en) {
  await page.getByLabel(m.auth.signup.fullName).fill(name);
  await page.getByLabel(m.auth.signup.email).fill(email);
  await page.getByLabel(m.auth.signup.password, { exact: true }).fill(PASSWORD);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: m.auth.signup.submit }).click();
}

async function expectSignedIn(page: Page) {
  await expect(page.getByRole("button", { name: en.common.accountMenu })).toBeVisible({ timeout: 15_000 });
}

test.describe("email account lifecycle", () => {
  test.skip(({ browserName }) => browserName === "webkit", "full lifecycle runs once (desktop Chromium)");

  test("sign up → verify by code → sign out → sign in → reset password", async ({ page }) => {
    const email = uniqueEmail("life");
    await ready(page, "/auth/signup");
    const t0 = Date.now();
    await signUp(page, email);

    await expect(page).toHaveURL(/\/auth\/verify/);
    await expect(page.getByText(email)).toBeVisible();
    await page.getByLabel(en.auth.verify.code).fill(await waitForCode(email, t0));
    await page.getByRole("button", { name: en.auth.verify.submit }).click();
    await expectSignedIn(page);

    // sign out from the account menu
    await page.getByRole("button", { name: en.common.accountMenu }).click();
    await page.getByRole("button", { name: en.common.signOut }).click();
    await expect(page.getByRole("link", { name: en.common.signIn })).toBeVisible();

    // sign in with different letter case
    await ready(page, "/auth/login");
    await page.getByLabel(en.auth.login.email).fill(email.toUpperCase());
    await page.getByLabel(en.auth.login.password, { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: en.auth.login.submit }).click();
    await expectSignedIn(page);

    // reset the password (ends signed in)
    await page.context().clearCookies();
    await ready(page, "/auth/reset");
    const t1 = Date.now();
    await page.getByLabel(en.auth.reset.email).fill(email);
    await page.getByRole("button", { name: en.auth.reset.submit }).click();
    await page.getByLabel(en.auth.reset.code).fill(await waitForCode(email, t1));
    await page.getByLabel(en.auth.reset.newPassword, { exact: true }).fill("Another-strong-2026!");
    await page.getByRole("button", { name: en.auth.reset.confirmSubmit }).click();
    await expectSignedIn(page);
  });

  test("wrong credentials show one generic error", async ({ page }) => {
    await ready(page, "/auth/login");
    await page.getByLabel(en.auth.login.email).fill(uniqueEmail("nobody"));
    await page.getByLabel(en.auth.login.password, { exact: true }).fill("Wrong-pass-0000");
    await page.getByRole("button", { name: en.auth.login.submit }).click();
    // filter by text: Next.js also renders a (hidden) role="alert" route announcer
    await expect(page.getByRole("alert").filter({ hasText: en.auth.errors.email_password_mismatch })).toBeVisible();
  });

  test("Hindi sign-up sends a Hindi email", async ({ page }) => {
    const email = uniqueEmail("hi");
    await ready(page, "/hi/auth/signup");
    const t0 = Date.now();
    await signUp(page, email, "आशा वर्मा", hi);
    await expect(page).toHaveURL(/\/hi\/auth\/verify/);
    const message = await waitForEmail(email, { since: t0 });
    expect(message.Subject).toContain("सत्यापन");
  });
});

test.describe("auth pages are accessible", () => {
  for (const path of ["/auth/signup", "/auth/login", "/auth/reset", "/auth/verify", "/legal/terms", "/legal/privacy"]) {
    for (const prefix of ["", "/hi"]) {
      for (const theme of ["light", "dark"] as const) {
        test(`${prefix}${path} (${theme})`, async ({ browser }) => {
          const context = await browser.newContext({ colorScheme: theme });
          const page = await context.newPage();
          await ready(page, `${prefix}${path}`);
          const results = await new AxeBuilder({ page })
            .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
            .analyze();
          const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
          expect(serious, JSON.stringify(serious.map((v) => [v.id, v.nodes.map((n) => n.target)]))).toEqual([]);
          await context.close();
        });
      }
    }
  }
});

test("mobile: sign-in form is usable at 360 px", async ({ page }) => {
  test.skip(!isMobile(page), "mobile only");
  await ready(page, "/auth/login");
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  await expect(page.getByRole("button", { name: en.auth.login.submit })).toBeVisible();
});
