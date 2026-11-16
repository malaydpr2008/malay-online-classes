// Slice 006 US3 (FR-015 to FR-022): a reported comment reaches the queue; a listed word waits hidden.
import AxeBuilder from "@axe-core/playwright";
import { type Browser, expect, type Page, test } from "./helpers/test";
import { ready, signUpAndVerify } from "./helpers/account";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

const COURSE = "/courses/python-for-beginners";
const QUEUE = "/cms-admin/snippets/engagement/commentforreview/";

function discussion(page: Page) {
  return page.getByTestId("discussion").locator("visible=true");
}

async function open(page: Page) {
  await ready(page, COURSE);
  const section = discussion(page);
  await section.scrollIntoViewIfNeeded();
  await expect(section.getByTestId("discussion-loaded")).toBeVisible();
  return section;
}

async function learnerSession(browser: Browser, tag: string) {
  const context = await browser.newContext();
  const page = await context.newPage();
  await signUpAndVerify(page, tag);
  return page;
}

async function post(page: Page, text: string) {
  const section = await open(page);
  await section.getByTestId("comment-input").first().fill(text);
  await section.getByTestId("comment-submit").first().click();
  await expect(section.getByTestId("comment-text").filter({ hasText: text })).toBeVisible();
  return section;
}

test("a reported comment stays public, reaches the queue, and an approval clears it", async ({ page, browser }) => {
  test.setTimeout(120_000);
  const stamp = `Reported ${Date.now()}`;
  const author = await learnerSession(browser, "mod-author");
  await post(author, stamp);

  const reporter = await learnerSession(browser, "mod-reporter");
  const section = await open(reporter);
  const item = section.getByTestId("comment").filter({ hasText: stamp });
  await item.getByRole("button", { name: "Report" }).click();
  const dialog = reporter.getByTestId("report-dialog").locator("visible=true");
  await expect(dialog).toBeVisible();
  const { violations } = await new AxeBuilder({ page: reporter }).include('[data-testid="report-dialog"]').analyze();
  expect(violations).toEqual([]);
  await dialog.getByLabel("Abuse or harassment").check();
  await dialog.getByLabel(/Anything to add/).fill("Please look");
  await dialog.getByRole("button", { name: "Send report" }).click();
  await expect(item.getByText("A moderator will take a look")).toBeVisible();

  // Still public: a report alone hides nothing
  const visitor = await (await browser.newContext()).newPage();
  const seen = await open(visitor);
  await expect(seen.getByText(stamp)).toBeVisible();

  await staffWithTwoFactor(page, "Reviewer", QUEUE);
  // the queue's menu item (with its count) lives in the Community group since slice 015
  const menu = page.getByRole("navigation", { name: "Main menu" });
  await menu.getByRole("button", { name: "Community", exact: true }).click();
  await expect(menu.getByRole("link", { name: /Comments to review \(\d+\)/ })).toBeVisible();
  await page.keyboard.press("Escape");
  const row = page.getByRole("row").filter({ hasText: stamp });
  await expect(row).toContainText("Abuse or harassment");
  await expect(row).toContainText("Please look");
  await row.getByRole("checkbox").check();
  await page.getByRole("link", { name: "Approve selected comments" }).click();
  await page.getByRole("button", { name: "Approve" }).click();
  await expect(page.getByText(/Approved 1/)).toBeVisible();
  await expect(page.getByRole("row").filter({ hasText: stamp })).toHaveCount(0);

  await ready(reporter, COURSE);
  const again = await open(reporter);
  await expect(
    again.getByTestId("comment").filter({ hasText: stamp }).getByText("Reported", { exact: true }),
  ).toBeVisible();
});

test("a listed word waits hidden, a moderator can release or hide it", async ({ page, browser }) => {
  test.setTimeout(120_000);
  const stamp = Date.now();
  const author = await learnerSession(browser, "mod-listed");
  const section = await post(author, `you bitch ${stamp}`);
  await expect(section.getByText("Awaiting review")).toBeVisible();

  const visitor = await (await browser.newContext()).newPage();
  const seen = await open(visitor);
  await expect(seen.getByText(`you bitch ${stamp}`)).toHaveCount(0);

  await staffWithTwoFactor(page, "Reviewer", QUEUE);
  const row = page.getByRole("row").filter({ hasText: String(stamp) });
  await expect(row).toContainText("Listed word");
  await expect(row).toContainText("bitch");
  await row.getByRole("checkbox").check();
  await page.getByRole("link", { name: "Hide selected comments" }).click();
  await page.getByRole("button", { name: "Hide" }).click();
  await expect(page.getByText(/Hidden 1/)).toBeVisible();

  const mine = await open(author);
  await expect(mine.getByText("Removed by a moderator")).toBeVisible();
  const stillOut = await open(visitor);
  await expect(stillOut.getByText(`you bitch ${stamp}`)).toHaveCount(0);
});

test("a Content Editor can't open the queue", async ({ page }) => {
  test.setTimeout(90_000);
  await staffWithTwoFactor(page, "Content Editor");
  await page.goto(QUEUE);
  await expect(page.getByRole("row").filter({ hasText: "A flagged comment waiting for review" })).toHaveCount(0);
  await expect(page.getByRole("link", { name: /Comments to review/ })).toHaveCount(0);
});
