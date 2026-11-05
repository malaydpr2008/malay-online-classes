// Slice 006 US4 (FR-023 to FR-025): the instructor is told, answers with a badge, pins, marks and hides.
// One seeded instructor teaches every seeded course, so "refused on another course" is proved in
// engagement/tests/test_instructor.py, not here.
import { expect, type Page, test } from "@playwright/test";
import { manage, ready, signUpAndVerify } from "./helpers/account";
import { waitForEmail } from "./helpers/mailpit";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

const COURSE = "/courses/python-for-beginners";

async function open(page: Page) {
  await ready(page, COURSE);
  const section = page.getByTestId("discussion").locator("visible=true");
  await section.scrollIntoViewIfNeeded();
  await expect(section.getByTestId("discussion-loaded")).toBeVisible();
  return section;
}

test("an instructor is emailed, replies with a badge, pins, marks an answer and hides", async ({ page, browser }) => {
  test.setTimeout(150_000);
  const { email } = await staffWithTwoFactor(page, "Instructor", "/admin/");
  manage("seed_engagement", "--link-instructor", email);

  const stamp = Date.now();
  const learnerPage = await (await browser.newContext()).newPage();
  await signUpAndVerify(learnerPage, "ask-instructor", "Meera Joshi");
  const asked = await open(learnerPage);
  await asked.getByTestId("comment-input").first().fill(`Question ${stamp}`);
  await asked.getByTestId("comment-submit").first().click();
  await expect(asked.getByTestId("comment-text").filter({ hasText: `Question ${stamp}` })).toBeVisible();

  const message = await waitForEmail(email, { subject: /New comment on/ });
  expect(message.Text).toContain(`Question ${stamp}`);
  expect(message.Text).toContain("Meera J.");
  expect(message.Text).toMatch(/#comment-\d+/);

  await asked.getByTestId("comment-input").first().fill(`Spam ${stamp}`);
  await asked.getByTestId("comment-submit").first().click();
  await expect(asked.getByTestId("comment-text").filter({ hasText: `Spam ${stamp}` })).toBeVisible();

  const section = await open(page);
  const question = section
    .getByTestId("comment")
    .filter({ hasText: `Question ${stamp}` })
    .first();
  await question.getByRole("button", { name: "Reply" }).first().click();
  await question.getByTestId("comment-input").fill(`Answer ${stamp}`);
  await question.getByTestId("comment-submit").click();
  const answer = question.getByTestId("comment").filter({ hasText: `Answer ${stamp}` });
  await expect(answer.getByText("Instructor", { exact: true })).toBeVisible();

  await question.getByTestId("moderator-menu").first().locator("summary").click();
  await question.getByRole("button", { name: "Pin", exact: true }).click();
  await expect(question.getByText("Pinned", { exact: true })).toBeVisible();
  await expect(section.getByTestId("comment").first()).toContainText(`Question ${stamp}`);

  await answer.getByTestId("moderator-menu").locator("summary").click();
  await answer.getByRole("button", { name: "Mark as answer" }).click();
  await expect(answer.getByText("Instructor answer", { exact: true })).toBeVisible();

  const spam = section.getByTestId("comment").filter({ hasText: `Spam ${stamp}` });
  await spam.getByTestId("moderator-menu").locator("summary").click();
  await spam.getByRole("button", { name: "Hide", exact: true }).click();
  await expect(section.getByText(`Spam ${stamp}`)).toHaveCount(0);

  const seen = await open(learnerPage);
  await expect(seen.getByText(`Spam ${stamp}`)).toBeVisible(); // the author still sees it, marked
  await expect(seen.getByText("Removed by a moderator")).toBeVisible();
  const visitor = await (await browser.newContext()).newPage();
  const publicView = await open(visitor);
  await expect(publicView.getByText(`Spam ${stamp}`)).toHaveCount(0);
  await expect(publicView.getByText("Instructor answer", { exact: true }).first()).toBeVisible();
  // Tidy up: this pin would otherwise sit above other specs' comments
  await question.getByRole("button", { name: "Unpin" }).click();
});

test("a link in an email opens the comment, even on a later page", async ({ page }) => {
  await signUpAndVerify(page, "deep-link");
  const section = await open(page);
  const text = `Linked ${Date.now()}`;
  await section.getByTestId("comment-input").first().fill(text);
  await section.getByTestId("comment-submit").first().click();
  const comment = section.getByTestId("comment").filter({ hasText: text });
  await expect(comment).toBeVisible();
  const id = await comment.getAttribute("id");
  await page.goto(`${COURSE}#${id}`);
  await page.reload();
  await expect(page.locator(`#${id}`).first()).toBeInViewport();
});
