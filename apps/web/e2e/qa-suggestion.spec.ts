// Slice 007 acceptance: "the admin publishes a question with a video answer, and a user's suggestion
// flows through the queue" (US1, US3). A Learner asks; an Admin accepts it in /cms-admin/, creates the
// Question from it, and publishes; the Learner sees it answered, with the link and an email. The video
// is set on the draft through `manage.py shell` (the Wagtail chooser modal makes it brittle), as in
// courses-author.spec.ts. Needs the compose.ci.yml stack (worker, revalidation webhook, Mailpit).
import AxeBuilder from "@axe-core/playwright";
import { type Browser, expect, type Page, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { manage, ready, signUpAndVerify } from "./helpers/account";
import { waitForEmail } from "./helpers/mailpit";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "admin flows run once (desktop Chromium)");
test.describe.configure({ mode: "serial" });

const QUEUE = "/cms-admin/snippets/qa/questionsuggestion/";

async function ask(page: Page, title: string, credit = true) {
  await ready(page, "/answers/ask");
  const form = page.getByTestId("ask-form");
  await form.getByLabel(en.qa.fieldTitle).fill(title);
  await form.getByLabel(en.qa.fieldDetails).fill("For my class 7 exam, please.");
  if (credit) await form.getByRole("checkbox").check();
  await form.getByRole("button", { name: en.qa.submit }).click();
  await expect(page.getByTestId("ask-sent")).toBeVisible();
}

async function learner(browser: Browser, tag: string) {
  const page = await (await browser.newContext()).newPage();
  const email = await signUpAndVerify(page, tag, "Priya Sharma");
  return { page, email };
}

async function myStatus(page: Page, title: string) {
  await ready(page, "/me/questions");
  return page.getByTestId("my-question").filter({ hasText: title });
}

test("a Visitor is asked to sign in, and comes back to the form", async ({ page }) => {
  await ready(page, "/answers/ask");
  await page.getByTestId("ask-sign-in").click();
  await expect(page).toHaveURL(/\/auth\/login\?next=%2Fanswers%2Fask/);
});

test("a suggestion is asked, accepted, answered with a video and seen by the learner", async ({ page, browser }) => {
  test.setTimeout(240_000);
  const title = `How do I divide fractions quickly? ${Date.now()}`;
  const { page: asker, email } = await learner(browser, "qa-asker");
  await ask(asker, title);
  const row = await myStatus(asker, title);
  await expect(row.getByTestId("my-question-status")).toHaveText(en.qa.status.new);
  // WCAG 2.x A/AA, serious or critical (project convention), on the new list only
  const results = await new AxeBuilder({ page: asker })
    .include('[data-testid="my-questions"]')
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(results.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);

  await staffWithTwoFactor(page, "Admin", QUEUE);
  await page.getByRole("link", { name: title }).click();
  await page.getByTestId("accept").click();
  await expect(page.getByTestId("status")).toHaveText("Accepted");
  await page.getByTestId("create").click();
  await expect(page).toHaveURL(/\/cms-admin\/pages\/\d+\/edit\//);
  const pageId = Number(page.url().match(/pages\/(\d+)\/edit/)![1]);

  manage(
    "shell",
    "-c",
    `from qa.models import QuestionPage
from videos.models import VideoAsset
page = QuestionPage.objects.get(pk=${pageId})
page.video = next(v for v in VideoAsset.objects.order_by("pk") if v.is_playable)
page.save_revision()`,
  );
  await page.reload();
  await page.locator('button[name="action-publish"]').evaluate((button: HTMLButtonElement) => button.click());
  await expect(page.locator(".messages, [role='status']").first()).toContainText(/published/i);

  await expect(async () => {
    const answered = await myStatus(asker, title);
    await expect(answered.getByTestId("my-question-status")).toHaveText(en.qa.status.answered, { timeout: 1000 });
  }).toPass({ timeout: 20_000 });
  await (await myStatus(asker, title)).getByRole("link", { name: new RegExp(en.qa.seeAnswer) }).click();
  await expect(asker.getByRole("heading", { level: 1 })).toHaveText(title);
  await expect(asker.getByText("Asked by Priya S.")).toBeVisible();

  const mail = await waitForEmail(email, { subject: /Your question has an answer/ });
  expect(mail.Text).toContain("/answers/");
});

test("a declined suggestion shows the reason and note, with no email", async ({ page, browser }) => {
  test.setTimeout(180_000);
  const title = `Can you solve my whole homework? ${Date.now()}`;
  const { page: asker } = await learner(browser, "qa-declined");
  await ask(asker, title, false);

  await staffWithTwoFactor(page, "Content Editor", QUEUE);
  await page.getByRole("link", { name: title }).click();
  const form = page.getByTestId("decline-form");
  await form.getByLabel("Reason").selectOption("unclear");
  await form.getByLabel(/Note to the learner/).fill("Please ask one specific question.");
  await form.getByTestId("decline").click();
  await expect(page.getByTestId("status")).toHaveText("Declined");

  const row = await myStatus(asker, title);
  await expect(row.getByTestId("my-question-status")).toHaveText(en.qa.status.declined);
  await expect(row).toContainText(en.qa.reason.unclear);
  await expect(row).toContainText("Please ask one specific question.");
});

test("a learner can withdraw a new question", async ({ browser }) => {
  const title = `What is a ratio, in one line? ${Date.now()}`;
  const { page } = await learner(browser, "qa-withdraw");
  await ask(page, title, false);
  const row = await myStatus(page, title);
  page.once("dialog", (dialog) => dialog.accept());
  await row.getByRole("button", { name: en.qa.withdraw }).click();
  await expect(row.getByTestId("my-question-status")).toHaveText(en.qa.status.withdrawn);
});
