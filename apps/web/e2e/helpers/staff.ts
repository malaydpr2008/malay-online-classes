import { expect, type Page } from "@playwright/test";
import en from "../../messages/en.json" with { type: "json" };
import { grantRole, PASSWORD, signUpAndVerify } from "./account";
import { typableTotp } from "./totp";

/**
 * A new staff member with the given role who has set up TOTP and used it in this session, ending
 * on `next` (e.g. /cms-admin/). Same flow as a real staff member: the admin sends them to 2FA setup.
 */
export async function staffWithTwoFactor(page: Page, role: string, next = "/cms-admin/") {
  const email = await signUpAndVerify(page, role.toLowerCase().replace(/\s+/g, "-"), `${role} Tester`);
  grantRole(email, role);
  await page.goto(next);
  await expect(page).toHaveURL(/\/me\/security\?setup=2fa/);
  await page.getByRole("button", { name: en.me.security.setUp }).click();
  const secret = (await page.getByTestId("totp-secret").textContent())!.trim();
  await page.getByLabel(en.me.security.code).fill(await typableTotp(secret));
  await page.getByRole("button", { name: en.me.security.verify }).click();
  const confirm = page.getByRole("form", { name: en.me.security.confirmTitle });
  await confirm.getByLabel(en.me.security.currentPassword).fill(PASSWORD);
  await confirm.getByRole("button", { name: en.me.security.confirm }).click();
  await page.getByRole("button", { name: en.me.security.codesSaved }).click();
  await page.getByRole("link", { name: en.me.security.continueAdmin }).click();
  return { email, secret };
}
