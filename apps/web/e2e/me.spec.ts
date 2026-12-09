// US3: profile and account settings (needs the full stack: API + Mailpit).
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { PNG_1PX, ready, signUpAndVerify } from "./helpers/account";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

test("edit profile; Hindi preference makes / open in Hindi", async ({ page }) => {
  await signUpAndVerify(page, "profile");
  await ready(page, "/me");
  await page.getByLabel(en.me.profile.fullName).fill("Priya Shah");
  await page.getByLabel(en.me.profile.phone).fill("+919876543210");
  await page.getByLabel(en.me.profile.language).selectOption("hi");
  await page.getByRole("button", { name: en.me.profile.save }).click();
  // choosing Hindi switches the site to Hindi
  await expect(page).toHaveURL(/\/hi\/me$/);
  await expect(page.locator("html")).toHaveAttribute("lang", "hi");
  await expect(page.getByLabel(hi.me.profile.fullName)).toHaveValue("Priya Shah");
  await page.goto("/");
  await expect(page).toHaveURL(/\/hi$/);
});

test("a phone typed the Indian way is saved in international form; a non-number is refused", async ({ page }) => {
  // slice 019 research R3: `98765 43210` used to be refused; the API now stores it as +919876543210
  await signUpAndVerify(page, "phone");
  await ready(page, "/me");
  await page.getByLabel(en.me.profile.phone).fill("12345");
  await page.getByRole("button", { name: en.me.profile.save }).click();
  await expect(page.getByText(en.me.errors.phone).first()).toBeVisible();
  await page.getByLabel(en.me.profile.phone).fill("98765 43210");
  await page.getByRole("button", { name: en.me.profile.save }).click();
  await expect(page.getByText(en.me.profile.saved)).toBeVisible();
  await page.reload();
  await expect(page.getByLabel(en.me.profile.phone)).toHaveValue("+919876543210");
});

test("avatar upload, validation and removal", async ({ page }) => {
  await signUpAndVerify(page, "avatar");
  await ready(page, "/me");
  const input = page.locator('input[type="file"]');

  await input.setInputFiles({ name: "big.png", mimeType: "image/png", buffer: Buffer.alloc(3 * 1024 * 1024) });
  await expect(page.getByText(en.me.errors.fileTooLarge).first()).toBeVisible();

  await input.setInputFiles({ name: "notes.txt", mimeType: "text/plain", buffer: Buffer.from("hello") });
  await expect(page.getByText(en.me.errors.fileInvalid).first()).toBeVisible();

  await input.setInputFiles({ name: "me.png", mimeType: "image/png", buffer: PNG_1PX });
  await expect(page.getByText(en.me.profile.uploaded)).toBeVisible();
  await expect(page.locator('img[src$=".webp"]').first()).toBeVisible();

  await page.getByRole("button", { name: en.me.profile.remove }).click();
  await expect(page.getByText(en.me.profile.removed)).toBeVisible();
});

test("anonymous /me goes to sign-in and comes back", async ({ page }) => {
  await ready(page, "/me");
  await expect(page).toHaveURL(/\/auth\/login\?next=%2Fme/);
});

test("/me/learning needs sign-in (FR-026)", async ({ page }) => {
  await ready(page, "/me/learning");
  await expect(page).toHaveURL(/\/auth\/login\?next=%2Fme%2Flearning/);
  await signUpAndVerify(page, "learning");
  await ready(page, "/me/learning");
  await expect(page.getByTestId("my-learning")).toBeVisible();
});

test("social-only user can't remove their last sign-in method", async ({ page }) => {
  await ready(page, "/auth/login");
  await page.getByRole("button", { name: en.auth.common.continueWith.replace("{provider}", "Dummy") }).click();
  await page.getByLabel(/account id/i).fill(String((Date.now() % 1_000_000_000) + 11));
  await page.getByLabel(/email/i).first().fill(`e2e-last-${Date.now()}@example.test`);
  await page.getByLabel(/email verified/i).check();
  await page.getByRole("button", { name: /log ?in|sign ?in|submit|authenticate/i }).click();
  await expect(page.getByRole("button", { name: en.common.accountMenu })).toBeVisible({ timeout: 15_000 });
  await expect(page).not.toHaveURL(/\/auth\/callback/); // the callback page redirects right after

  await ready(page, "/me/security");
  await page.getByRole("button", { name: en.me.security.disconnect }).click();
  await expect(page.getByText(en.me.security.lastMethod)).toBeVisible();
  // the setting-a-password path is offered instead
  await expect(page.getByRole("button", { name: en.me.security.setPassword })).toBeVisible();
});
