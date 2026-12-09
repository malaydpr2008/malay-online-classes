// Slice 019 · member profiles. US1: the phone card once signed up (sign-up itself unchanged, owner D7).
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import { PASSWORD, ready, signUpAndVerify } from "./helpers/account";
import { slow } from "./helpers/gate";
import { uniqueEmail, waitForCode } from "./helpers/mailpit";
import { ARTICLE } from "./helpers/progress";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

const COURSE = "/courses/algebra-basics";
const card = (page: import("@playwright/test").Page) => page.locator("[data-phone-card]");

test("a new member lands where sign-up returns them and adds a phone from the card", async ({ page }) => {
  // the existing sign-up steps, started from a course page as the header's link does
  const email = uniqueEmail("phone-card");
  await ready(page, `/auth/signup?next=${encodeURIComponent(COURSE)}`);
  const t0 = Date.now();
  await page.getByLabel(en.auth.signup.fullName).fill("Card Member");
  await page.getByLabel(en.auth.signup.email).fill(email);
  await page.getByLabel(en.auth.signup.password, { exact: true }).fill(PASSWORD);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: en.auth.signup.submit }).click();
  await expect(page).toHaveURL(/\/auth\/verify/);
  await page.getByLabel(en.auth.verify.code).fill(await waitForCode(email, t0));
  await page.getByRole("button", { name: en.auth.verify.submit }).click();

  // sign-up returns to the course, as before; the card appears there
  await expect(page).toHaveURL(new RegExp(`${COURSE}$`), { timeout: slow(15_000) });
  await expect(card(page)).toBeVisible({ timeout: slow(15_000) });
  const landed = Date.now();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible(); // the content is all there underneath

  await card(page).getByRole("link", { name: en.welcome.card.add }).click();
  await expect(page).toHaveURL(/\/me\/welcome\?next=/);
  await page.getByLabel(en.me.welcome.phone).fill("098765 43210");
  await page.getByRole("button", { name: en.me.welcome.save }).click();
  await expect(page).toHaveURL(new RegExp(`${COURSE}$`), { timeout: slow(15_000) });
  expect(Date.now() - landed, "landing → phone saved (SC-001)").toBeLessThan(slow(30_000));

  await page.waitForLoadState("load");
  await page.waitForTimeout(1_000); // the session answer arrives after load
  await expect(card(page)).toBeHidden();
  await ready(page, "/me");
  await expect(page.getByLabel(en.me.profile.phone)).toHaveValue("+919876543210");
});

test("Later hides the card for good; /me keeps a quiet reminder", async ({ page }) => {
  await signUpAndVerify(page, "phone-later");
  await ready(page, ARTICLE);
  await expect(card(page)).toBeVisible({ timeout: slow(15_000) });
  await card(page).getByRole("button", { name: en.welcome.card.later }).click();
  await expect(card(page)).toBeHidden();

  for (const path of ["/courses", COURSE]) {
    await ready(page, path);
    await page.waitForLoadState("load");
    await page.waitForTimeout(1_000);
    await expect(card(page)).toBeHidden();
  }
  await ready(page, "/me");
  await expect(page.getByText(en.me.profile.phoneMissing)).toBeVisible();
});

test("never on the sign-in pages or the phone page itself, and never for visitors", async ({ page }) => {
  await ready(page, COURSE);
  await page.waitForLoadState("load");
  await page.waitForTimeout(1_000);
  await expect(card(page)).toBeHidden();

  await signUpAndVerify(page, "phone-pages");
  for (const path of ["/me/welcome", "/hi/me/welcome"]) {
    await ready(page, path);
    await page.waitForLoadState("load");
    await page.waitForTimeout(1_000);
    await expect(card(page)).toBeHidden();
  }
});
