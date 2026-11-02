// US4: staff must set up two-step verification before the admin opens (needs the compose.ci.yml
// stack: API + Mailpit, and `docker compose exec` to grant the role).
import { type Browser, expect, type Page, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { grantRole, PASSWORD, ready, signUpAndVerify } from "./helpers/account";
import { freshTotp, totp } from "./helpers/totp";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

const ADMIN_HEADING = "Administration"; // SecureAdminSite.index_title

/** Signs in from a brand-new browser context (no cookies), with a second-step code. */
async function signIn(browser: Browser, email: string, secondStep: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await ready(page, "/auth/login?next=%2Fadmin%2F");
  await page.getByLabel(en.auth.login.email).fill(email);
  await page.getByLabel(en.auth.login.password, { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: en.auth.login.submit }).click();
  await page.getByLabel(en.auth.login.twoFactorCode).fill(secondStep);
  await page.getByRole("button", { name: en.auth.login.twoFactorSubmit }).click();
  return page;
}

test("staff: forced 2FA setup → admin; sign in again with TOTP; a recovery code works once", async ({
  browser,
  page,
}) => {
  test.setTimeout(150_000); // each fresh TOTP code may wait up to one 30 s window

  const email = await signUpAndVerify(page, "staff", "Staff Member");
  grantRole(email, "Teacher");

  // the admin sends staff without 2FA to the setup screen
  await page.goto("/admin/");
  await expect(page).toHaveURL(/\/me\/security\?setup=2fa/);
  await expect(page.getByText(en.me.security.requiredBanner)).toBeVisible();

  await page.getByRole("button", { name: en.me.security.setUp }).click();
  await expect(page.getByRole("img", { name: en.me.security.qrAlt })).toBeVisible();
  const secret = (await page.getByTestId("totp-secret").textContent())!.trim();
  const firstCode = totp(secret);
  await page.getByLabel(en.me.security.code).fill(firstCode);
  await page.getByRole("button", { name: en.me.security.verify }).click();

  // allauth asks to confirm the password before enabling 2FA, then the action resumes
  const confirm = page.getByRole("form", { name: en.me.security.confirmTitle });
  await confirm.getByLabel(en.me.security.currentPassword).fill(PASSWORD);
  await confirm.getByRole("button", { name: en.me.security.confirm }).click();

  const codes = page.getByRole("list", { name: en.me.security.codesTitle }).getByRole("listitem");
  await expect(codes).toHaveCount(10);
  const recoveryCode = (await codes.first().textContent())!.trim();
  await page.getByRole("button", { name: en.me.security.codesSaved }).click();
  await expect(page.getByText(en.me.security.twoFactorOn)).toBeVisible();
  await expect(page.getByText(en.me.security.staffRequired)).toBeVisible();
  await expect(page.getByRole("button", { name: en.me.security.turnOff })).toHaveCount(0);

  // confirming the first code counted as 2FA for this session: the admin opens straight away
  await page.getByRole("link", { name: en.me.security.continueAdmin }).click();
  await expect(page.getByRole("heading", { name: ADMIN_HEADING })).toBeVisible();

  // the admin's "confirm a code" step (/auth/login?reauth=mfa): code only, no password
  const secondCode = await freshTotp(secret, firstCode);
  await ready(page, "/auth/login?reauth=mfa&next=%2Fadmin%2F");
  await expect(page.getByLabel(en.auth.login.password, { exact: true })).toHaveCount(0);
  await page.getByLabel(en.auth.login.twoFactorCode).fill(secondCode);
  await page.getByRole("button", { name: en.auth.login.twoFactorSubmit }).click();
  await expect(page.getByRole("heading", { name: ADMIN_HEADING })).toBeVisible();

  // a new session: password + authenticator code → admin
  const withTotp = await signIn(browser, email, await freshTotp(secret, secondCode));
  await expect(withTotp.getByRole("heading", { name: ADMIN_HEADING })).toBeVisible();

  // a recovery code works instead of the app code …
  const withRecovery = await signIn(browser, email, recoveryCode);
  await expect(withRecovery.getByRole("heading", { name: ADMIN_HEADING })).toBeVisible();

  // … but only once
  const reused = await signIn(browser, email, recoveryCode);
  await expect(reused.getByRole("alert").filter({ hasText: en.auth.errors.incorrect_code })).toBeVisible();
});
