// US2: social sign-in through the real redirect pipeline, using allauth's dummy provider
// (enabled only in dev/CI — config.settings.ci; the prod guard rejects it).
import { expect, type Page, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import { uniqueEmail, waitForCode } from "./helpers/mailpit";

test.skip(({ browserName }) => browserName === "webkit", "social flows run once (desktop Chromium)");

async function ready(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

async function continueWithDummy(page: Page, fields: { id: number; email?: string; verified?: boolean }) {
  await page.getByRole("button", { name: en.auth.common.continueWith.replace("{provider}", "Dummy") }).click();
  // allauth's dummy provider renders its own (server) form
  await page.getByLabel(/account id/i).fill(String(fields.id));
  // the form has "Email" then "Email verified": the first email-labelled control is the address
  if (fields.email) await page.getByLabel(/email/i).first().fill(fields.email);
  if (fields.verified) await page.getByLabel(/email verified/i).check();
  await page.getByRole("button", { name: /log ?in|sign ?in|submit|authenticate/i }).click();
}

const accountMenu = (page: Page) => page.getByRole("button", { name: en.common.accountMenu });

test("new user signs up with a social provider", async ({ page }) => {
  await ready(page, "/auth/signup");
  await continueWithDummy(page, { id: Date.now() % 1_000_000_000, email: uniqueEmail("social"), verified: true });
  await expect(accountMenu(page)).toBeVisible({ timeout: 15_000 });
});

test("provider without email: user adds name, email and terms, then verifies by code", async ({ page }) => {
  const email = uniqueEmail("noemail");
  await ready(page, "/auth/login");
  await continueWithDummy(page, { id: (Date.now() % 1_000_000_000) + 7 });
  await expect(page.getByRole("heading", { name: en.auth.social.needEmailTitle })).toBeVisible();
  await page.getByLabel(en.auth.signup.fullName).fill("Neha Singh");
  await page.getByLabel(en.auth.signup.email).fill(email);
  await page.getByRole("checkbox").check();
  const t0 = Date.now();
  await page.getByRole("button", { name: en.auth.social.continue }).click();
  await expect(page).toHaveURL(/\/auth\/verify/);
  await page.getByLabel(en.auth.verify.code).fill(await waitForCode(email, t0));
  await page.getByRole("button", { name: en.auth.verify.submit }).click();
  await expect(accountMenu(page)).toBeVisible({ timeout: 15_000 });
});

test("a failed provider sign-in shows the error page with ways forward", async ({ page }) => {
  await ready(page, "/auth/error");
  await expect(page.getByText(en.auth.social.errorBody)).toBeVisible();
  await expect(page.getByRole("link", { name: en.auth.social.useEmail })).toBeVisible();
});

test("the callback tells a cancel apart from a fault on our side (home-cloud R21)", async ({ page }) => {
  await ready(page, "/auth/callback?error=cancelled&error_process=login");
  await expect(page.getByText(en.auth.social.errorBodyCancelled)).toBeVisible();
  await ready(page, "/auth/callback?error=unknown&error_process=login");
  await expect(page.getByText(en.auth.social.errorBodySite)).toBeVisible();
  await expect(page.getByRole("link", { name: en.auth.social.useEmail })).toBeVisible();
});
