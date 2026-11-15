// Slice 005 acceptance 2 (US3, SC-002): a Visitor's progress follows them when they sign in.
import { expect, type Page, test } from "./helpers/test";
import { slow } from "./helpers/gate";
import { ready, signUpAndVerify } from "./helpers/account";
import { uniqueEmail } from "./helpers/mailpit";
import { ARTICLE, currentRow, secondDevice } from "./helpers/progress";

const STORE = "moc-progress";
const MERGE = "**/api/v1/me/progress/merge/";

// A sign-in navigates: reading during it throws ("Execution context was destroyed"); polls then try again.
const NAVIGATING = "(navigating)";
const stored = (page: Page) => page.evaluate((key) => localStorage.getItem(key), STORE).catch(() => NAVIGATING);

async function completeAsVisitor(page: Page) {
  await ready(page, ARTICLE);
  await page.getByTestId("mark-complete").click();
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  await expect.poll(() => stored(page)).not.toBeNull();
}

test("a Visitor's ticks stay on the device, with a note; home and catalog show none of it", async ({ page }) => {
  const calls: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/me/progress/")) calls.push(request.url());
  });
  await completeAsVisitor(page);
  await expect(currentRow(page)).toHaveAttribute("data-done", "");
  await expect(page.getByTestId("signin-note")).toBeVisible();

  await ready(page, ARTICLE);
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  await ready(page, "/courses/algebra-basics");
  await expect(page.getByRole("link", { name: /^Resume / })).toBeVisible();

  await page.getByTestId("signin-note").getByRole("button").click();
  await expect(page.getByTestId("signin-note")).toHaveCount(0);
  await ready(page, "/courses/algebra-basics");
  await expect(page.getByTestId("signin-note")).toHaveCount(0);

  for (const path of ["/", "/courses"]) {
    await ready(page, path);
    await expect(page.locator(".progress-ring")).toHaveCount(0);
    await expect(page.locator('[data-block="continue_learning"]')).toBeHidden(); // no gap either
    await expect(page.locator("[data-enhance='continue-learning']:not([hidden])")).toHaveCount(0);
  }
  expect(calls).toEqual([]);
});

test("signing up keeps the progress, and it reaches another device", async ({ page, browser }) => {
  await completeAsVisitor(page);
  const email = await signUpAndVerify(page, "merge-new");
  await expect.poll(() => stored(page)).toBeNull();

  const { context, page: phone } = await secondDevice(browser, email);
  await ready(phone, ARTICLE);
  await expect(phone.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  await context.close();
});

test("an interrupted merge finishes on the next page, and nothing is lost or doubled", async ({ page, browser }) => {
  await completeAsVisitor(page);
  await page.route(MERGE, (route) => route.abort());
  const email = await signUpAndVerify(page, "merge-retry");
  expect(await stored(page)).not.toBeNull();

  await page.unroute(MERGE);
  await ready(page, "/courses");
  await expect.poll(() => stored(page)).toBeNull();

  const { context, page: phone } = await secondDevice(browser, email);
  await ready(phone, ARTICLE);
  await expect(phone.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  await context.close();
});

test("unusable local data is dropped instead of being retried forever", async ({ page }) => {
  await signUpAndVerify(page, "merge-corrupt");
  await page.evaluate((key) => localStorage.setItem(key, "{broken"), STORE);
  await ready(page, "/courses");
  await expect.poll(() => stored(page)).toBeNull();
});

test("after signing out the device shows no account progress", async ({ page }) => {
  await signUpAndVerify(page, "merge-out");
  await ready(page, ARTICLE);
  await page.getByTestId("mark-complete").click();
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  expect(await stored(page)).toBeNull(); // a Learner's progress is never written to the device

  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/127\.0\.0\.1:\d+\/?$/);
  await ready(page, ARTICLE);
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "false");
  await expect(currentRow(page)).not.toHaveAttribute("data-done", "");
});

test("signing up through a social provider merges too", async ({ page, browserName }) => {
  test.skip(browserName === "webkit", "social flows run once (desktop Chromium)");
  await completeAsVisitor(page);
  await ready(page, "/auth/signup");
  await page.getByRole("button", { name: "Continue with Dummy" }).click();
  await page.getByLabel(/account id/i).fill(String(Date.now() % 1_000_000_000));
  await page.getByLabel(/email/i).first().fill(uniqueEmail("merge-social"));
  await page.getByLabel(/email verified/i).check();
  await page.getByRole("button", { name: /log ?in|sign ?in|submit|authenticate/i }).click();
  await expect(page.getByRole("button", { name: "Account menu" })).toBeVisible({ timeout: slow(15_000) });
  await expect.poll(() => stored(page)).toBeNull();
  await ready(page, ARTICLE);
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
});
