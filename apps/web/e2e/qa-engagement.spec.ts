// Slice 007 US4 (FR-018): Questions get the slice 006 discussion, shared by both language versions,
// and a reported comment on a Question reaches the moderation queue. Data: `seed_qa`.
import { type Browser, expect, type Page, test } from "@playwright/test";
import { ready, signUpAndVerify } from "./helpers/account";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

const QUESTION = "/answers/demo-q07";
const QUEUE = "/cms-admin/snippets/engagement/commentforreview/";

async function open(page: Page, path = QUESTION) {
  await ready(page, path);
  const section = page.getByTestId("discussion").locator("visible=true");
  await section.scrollIntoViewIfNeeded();
  await expect(section.getByTestId("discussion-loaded")).toBeVisible();
  return section;
}

async function learnerSession(browser: Browser, tag: string) {
  const page = await (await browser.newContext()).newPage();
  await signUpAndVerify(page, tag);
  return page;
}

test("a comment on an answer shows in both languages and a report reaches the queue", async ({ page, browser }) => {
  test.setTimeout(150_000);
  const text = `Thanks for this answer ${Date.now()}`;
  const author = await learnerSession(browser, "qa-commenter");
  const section = await open(author);
  await section.getByTestId("comment-input").first().fill(text);
  await section.getByTestId("comment-submit").first().click();
  await expect(section.getByTestId("comment-text").filter({ hasText: text })).toBeVisible();

  const visitor = await (await browser.newContext()).newPage();
  const hindi = await open(visitor, `/hi${QUESTION}`);
  await expect(hindi.getByTestId("comment-text").filter({ hasText: text })).toBeVisible();

  const reporter = await learnerSession(browser, "qa-reporter");
  const seen = await open(reporter);
  await seen.getByTestId("comment").filter({ hasText: text }).getByRole("button", { name: "Report" }).click();
  const dialog = reporter.getByTestId("report-dialog").locator("visible=true");
  await dialog.getByLabel("Spam").check();
  await dialog.getByRole("button", { name: "Send report" }).click();
  await expect(seen.getByText("A moderator will take a look")).toBeVisible();

  await staffWithTwoFactor(page, "Reviewer", QUEUE);
  const row = page.getByRole("row").filter({ hasText: text });
  await expect(row).toBeVisible();
  await expect(row).toContainText("Question:");
});

test("the like button works on an answer", async ({ browser }) => {
  const page = await learnerSession(browser, "qa-liker");
  await ready(page, "/answers/demo-q10");
  const like = page.getByTestId("like-question");
  await expect(like).toHaveAttribute("aria-pressed", "false");
  await like.click();
  await expect(like).toHaveAttribute("aria-pressed", "true");
  await page.reload();
  await expect(page.getByTestId("like-question")).toHaveAttribute("aria-pressed", "true");
});
