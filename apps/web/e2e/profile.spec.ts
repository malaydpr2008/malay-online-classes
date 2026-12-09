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
  await page.getByLabel(en.me.welcome.phone, { exact: true }).fill("098765 43210");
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
  // in the page itself: the (hidden) banner above <main> says much the same
  await expect(page.getByRole("main").getByText(en.me.profile.phoneMissing)).toBeVisible();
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

// ── US2: More about you, all optional (owner D6) ─────────────────────────────────────────

test("answers any part of More about you, keeps it, clears it, and reads it in Hindi", async ({ page }) => {
  await signUpAndVerify(page, "details");
  await ready(page, "/me");
  const details = page.locator("[data-profile-details]");
  await expect(details.getByText(en.me.details.noteTitle)).toBeVisible();

  await expect(details.getByLabel("Class / course / exam")).toHaveCount(0); // only for Students
  await details.getByLabel("I am a").selectOption("student");
  await details.getByLabel("Class / course / exam").selectOption("class-10");
  await details.getByLabel("City / town").fill("Dungarpur");
  await details.getByLabel(en.me.details.bio).fill("I like algebra.");
  await details.getByRole("button", { name: en.me.details.save }).click();
  await expect(details.getByText(en.me.details.saved)).toBeVisible();

  await page.reload();
  await expect(details.getByLabel("City / town")).toHaveValue("Dungarpur");
  await expect(details.getByLabel("Class / course / exam")).toHaveValue("class-10");
  await expect(details.getByLabel(en.me.details.bio)).toHaveValue("I like algebra.");
  await expect(details.getByText(en.me.details.noteTitle)).toHaveCount(0); // something is answered

  await details.getByLabel("City / town").fill("");
  await details.getByRole("button", { name: en.me.details.save }).click();
  await expect(details.getByText(en.me.details.saved)).toBeVisible();
  await page.reload();
  await expect(details.getByLabel("City / town")).toHaveValue("");

  await ready(page, "/hi/me");
  await expect(page.locator("[data-profile-details]").getByLabel("मैं हूँ")).toHaveValue("student");
});

test("the note can be hidden for good", async ({ page }) => {
  await signUpAndVerify(page, "details-note");
  await ready(page, "/me");
  const details = page.locator("[data-profile-details]");
  await details.getByRole("button", { name: en.me.details.noteDismiss }).click();
  await expect(details.getByText(en.me.details.noteTitle)).toHaveCount(0);
  await page.reload();
  await expect(details.getByLabel("I am a")).toBeVisible();
  await expect(details.getByText(en.me.details.noteTitle)).toHaveCount(0);
});

test("nothing is forced: a member with an empty profile and a visitor reach every kind of page (SC-002)", async ({
  page,
}) => {
  const pages = ["/", COURSE, ARTICLE, "/blog/how-to-study-maths", "/answers/demo-q01", "/donate"];
  const visit = async () => {
    for (const path of pages) {
      await ready(page, path);
      await expect(page).toHaveURL(new RegExp(`${path === "/" ? "/" : path}$`));
      await expect(page.locator("main")).toBeVisible();
      await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
    }
  };
  await visit();
  await signUpAndVerify(page, "details-none");
  await visit();
});
