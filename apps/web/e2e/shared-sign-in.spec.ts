// Slice 026g: one Malay Online Classes account signs people in to other sites (OpenID Connect).
// The other site is the fake one at /accounts/test-site/ (OIDC_TEST_SITE, dev/CI only); it registers
// itself as "devsite" and shows the claims it received in <dd data-claim="…">.
import { expect, type Page, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { uniqueEmail, waitForCode } from "./helpers/mailpit";

test.skip(({ browserName }) => browserName === "webkit", "shared sign-in runs once (desktop Chromium)");

const SITE = "/accounts/test-site/";
const SITE_NAME = "Dev site";
// SC-003: a site receives only these (picture only when the member has a photo).
const ALLOWED_CLAIMS = ["email", "email_verified", "locale", "name", "picture", "sub"];

const status = (page: Page) => page.locator("#status");
const claim = (page: Page, key: string) => page.locator(`dd[data-claim="${key}"]`);

async function openSite(page: Page, lang = "") {
  await page.goto(lang ? `${SITE}?ui_locales=${lang}` : SITE);
}

async function hydrated(page: Page) {
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

/** The plain screen: the site's name, the terms line, and none of the main site's shell. */
async function expectPlainScreen(page: Page, m = en) {
  await hydrated(page);
  await expect(page.getByRole("heading", { name: m.auth.site.title.replace("{site}", SITE_NAME) })).toBeVisible();
  await expect(page.getByText(m.auth.site.terms)).toBeVisible();
  await expect(page.locator("header").first()).toBeHidden();
  await expect(page.getByRole("contentinfo")).toBeHidden();
}

async function expectSignedInAtSite(page: Page, email: string) {
  await expect(page).toHaveURL(new RegExp(`${SITE}$`), { timeout: 20_000 });
  await expect(status(page)).toHaveText("signed in");
  await expect(claim(page, "email")).toHaveText(email);
  await expect(claim(page, "email_verified")).toHaveText("True");
  const keys = await page.locator("dd[data-claim]").evaluateAll((els) => els.map((e) => e.getAttribute("data-claim")));
  for (const key of keys) expect(ALLOWED_CLAIMS).toContain(key);
}

async function signUpWithoutPassword(page: Page, email: string, name: string, m = en) {
  await page.getByRole("link", { name: m.auth.login.signUp }).click();
  await expect(page).toHaveURL(/\/auth\/signup\?next=/);
  await page.getByLabel(m.auth.signup.fullName).fill(name);
  await page.getByLabel(m.auth.signup.email).fill(email);
  await page.getByRole("checkbox").check();
  const t0 = Date.now();
  await page.getByRole("button", { name: m.auth.signup.submit }).click();
  await expect(page).toHaveURL(/\/auth\/verify/);
  await page.getByLabel(m.auth.verify.code).fill(await waitForCode(email, t0));
  await page.getByRole("button", { name: m.auth.verify.submit }).click();
}

/** The newest code sent since `since`, skipping `stale` (emails leave by a queue, so an older one can arrive late). */
async function freshCode(email: string, since: number, stale?: string): Promise<string> {
  const deadline = Date.now() + 20_000;
  for (;;) {
    const code = await waitForCode(email, since);
    if (code !== stale || Date.now() > deadline) return code;
    await new Promise((r) => setTimeout(r, 500));
  }
}

async function signInByCode(page: Page, email: string, m = en, stale?: string) {
  await page.getByLabel(m.auth.login.email).fill(email);
  const t0 = Date.now();
  await page.getByRole("button", { name: m.auth.login.emailCode }).click();
  await page.getByLabel(m.auth.login.code).fill(await freshCode(email, t0, stale));
  await page.getByRole("button", { name: m.auth.login.codeSubmit }).click();
}

async function signOutAtSite(page: Page, both: boolean) {
  await page.locator("#sign-out").click();
  await expect(page.getByRole("heading", { name: "Also sign out of Malay Online Classes?" })).toBeVisible();
  await page.getByRole("button", { name: both ? /sign out of both/ : /stay signed in/ }).click();
  await expect(page).toHaveURL(new RegExp(`${SITE}$`));
  await expect(status(page)).toHaveText("signed out");
}

test("new member: sign up by name and email code on the plain screen, back on the site (US2, US4)", async ({
  page,
}) => {
  const email = uniqueEmail("shared");
  await openSite(page);
  await page.locator("#sign-in").click();
  await expect(page).toHaveURL(/\/auth\/login\?next=%2Fidentity%2Fo%2Fauthorize/);
  await expectPlainScreen(page);

  await signUpWithoutPassword(page, email, "Ravi Shared");
  await expectSignedInAtSite(page, email);
  await expect(claim(page, "name")).toHaveText("Ravi Shared");

  // already signed in on the main site: the next sign-in is immediate (SC-002, US1-3)
  await page.locator("#check").click();
  await expectSignedInAtSite(page, email);

  // sign out of the site only: the main site still knows the member
  await signOutAtSite(page, false);
  await page.locator("#sign-in").click();
  await expectSignedInAtSite(page, email);

  // sign out of both: the next sign-in asks again (US4)
  await signOutAtSite(page, true);
  await page.locator("#check").click();
  await expect(status(page)).toHaveText("signed out");
  await expect(page.locator("#error")).toHaveText("login_required");

  // an existing member signs in by an emailed code; a wrong code shows the usual message first
  await page.locator("#sign-in").click();
  await expectPlainScreen(page);
  await page.getByLabel(en.auth.login.email).fill(email);
  const tWrong = Date.now();
  await page.getByRole("button", { name: en.auth.login.emailCode }).click();
  const firstCode = await waitForCode(email, tWrong);
  await page.getByLabel(en.auth.login.code).fill(firstCode === "000000" ? "111111" : "000000");
  await page.getByRole("button", { name: en.auth.login.codeSubmit }).click();
  await expect(
    page
      .getByRole("alert")
      .filter({ hasText: new RegExp(`${en.auth.errors.invalid_code}|${en.auth.errors.incorrect_code}`) }),
  ).toBeVisible();
  await page.context().clearCookies();
  await openSite(page);
  await page.locator("#sign-in").click();
  await expectPlainScreen(page);
  await signInByCode(page, email, en, firstCode);
  await expectSignedInAtSite(page, email);
});

test("Hindi: the site's language carries to the plain screen and the code email (US2)", async ({ page }) => {
  const email = uniqueEmail("shared-hi");
  await openSite(page, "hi");
  await page.locator("#sign-in").click();
  await expect(page).toHaveURL(/\/hi\/auth\/login\?next=/);
  await expectPlainScreen(page, hi);
  await expect(page.getByRole("link", { name: hi.auth.site.switchLanguage })).toBeVisible();
  await signUpWithoutPassword(page, email, "आशा साझा", hi);
  await expectSignedInAtSite(page, email);
  await expect(claim(page, "locale")).toHaveText("hi");
});

test("a provider button on the site goes straight to the provider and back (US1)", async ({ page }) => {
  const email = uniqueEmail("shared-dummy");
  await openSite(page);
  await page.locator("#sign-in-dummy").click();
  await expect(page).toHaveURL(/\/auth\/site\/google\?/);
  // allauth's dummy provider renders its own (server) form
  await page.getByLabel(/account id/i).fill(String(Date.now() % 1_000_000_000));
  await page.getByLabel(/email/i).first().fill(email);
  await page.getByLabel(/email verified/i).check();
  await page.getByRole("button", { name: /log ?in|sign ?in|submit|authenticate/i }).click();
  await expectSignedInAtSite(page, email);
});

test("a request from an unknown site stops on an error page, never redirects (US3)", async ({ page }) => {
  const response = await page.goto(
    "/identity/o/authorize?client_id=nobody&redirect_uri=https%3A%2F%2Fevil.example%2Fcb&response_type=code&scope=openid",
  );
  expect(response?.status()).toBe(400);
  expect(new URL(page.url()).host).not.toBe("evil.example");
});
