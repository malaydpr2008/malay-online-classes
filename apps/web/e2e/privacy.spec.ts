// US5: consent history, "download my data" and account deletion with a 30-day grace period
// (needs the full stack: API + worker + Mailpit).
import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { PASSWORD, ready, signUpAndVerify } from "./helpers/account";
import { waitForEmail } from "./helpers/mailpit";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

test("consent history and a data export that contains my account", async ({ page }) => {
  const email = await signUpAndVerify(page, "export");
  await ready(page, "/me/privacy");

  await expect(page.getByText(en.me.privacy.source.email_signup, { exact: false })).toBeVisible();

  await page.getByRole("button", { name: en.me.privacy.exportStart }).click();
  const link = page.getByRole("link", { name: en.me.privacy.exportDownload });
  await expect(link).toBeVisible({ timeout: 60_000 }); // built by the Celery worker
  const [download] = await Promise.all([page.waitForEvent("download"), link.click()]);
  expect(download.suggestedFilename()).toMatch(/^malay-online-classes-data-\d{4}-\d{2}-\d{2}\.json$/);
  const data = JSON.parse(await readFile((await download.path())!, "utf-8"));
  expect(data.profile.email).toBe(email);
  expect(data.consents).toHaveLength(1);
  expect(JSON.stringify(data)).not.toContain("pbkdf2");
});

test("delete my account → signed out + email; signing in again cancels it", async ({ page }) => {
  const email = await signUpAndVerify(page, "delete");
  await ready(page, "/me/privacy");

  await page.getByRole("button", { name: en.me.privacy.deleteStart }).click();
  const confirmButton = page.getByRole("button", { name: en.me.privacy.deleteConfirm });
  await expect(confirmButton).toBeDisabled(); // until the user ticks "I understand"
  await page.getByLabel(en.me.privacy.deleteUnderstand).check();
  const t0 = Date.now();
  await confirmButton.click();

  // a password confirmation first (the sign-up session is older than a fresh confirmation)
  const confirm = page.getByRole("form", { name: en.me.security.confirmTitle });
  await confirm.getByLabel(en.me.security.currentPassword).fill(PASSWORD);
  await confirm.getByRole("button", { name: en.me.security.confirm }).click();

  await expect(page.getByRole("status").filter({ hasText: /deactivated and will be deleted on/ })).toBeVisible();
  await waitForEmail(email, { subject: /Your account will be deleted on/, since: t0 });

  // the session ended: the account pages send us to sign in
  await page.getByRole("button", { name: en.me.privacy.home }).click();
  await expect(page.getByRole("link", { name: en.common.signIn })).toBeVisible();

  // signing in during the grace period cancels the deletion
  const t1 = Date.now();
  await ready(page, "/auth/login");
  await page.getByLabel(en.auth.login.email).fill(email);
  await page.getByLabel(en.auth.login.password, { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: en.auth.login.submit }).click();
  await expect(page.getByRole("button", { name: en.common.accountMenu })).toBeVisible({ timeout: 15_000 });
  await waitForEmail(email, { subject: /Account deletion cancelled/, since: t1 });
});
