// Slice 006 US2 (FR-006 to FR-014): anyone reads, Learners write. Each test writes on a lesson and with a
// new account, so the 5-a-minute limit applies to one test only.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";
import { ready, signUpAndVerify } from "./helpers/account";
import { ARTICLE } from "./helpers/progress";

const SEEDED = "/courses/algebra-basics"; // seed_engagement: a thread with a reply

function discussion(page: Page) {
  return page.getByTestId("discussion").locator("visible=true");
}

async function openDiscussion(page: Page, path: string) {
  await ready(page, path);
  // On phones a lesson's discussion is a tab
  const tab = page.getByRole("tab", { name: /^(Comments|टिप्पणियाँ)$/ });
  if (await tab.isVisible()) await tab.click();
  const section = discussion(page);
  await section.scrollIntoViewIfNeeded();
  await expect(section.getByTestId("discussion-loaded")).toBeVisible();
  return section;
}

async function post(section: ReturnType<typeof discussion>, text: string) {
  await section.getByTestId("comment-input").first().fill(text);
  await section.getByTestId("comment-submit").first().click();
  await expect(section.getByTestId("comment-text").filter({ hasText: text })).toBeVisible();
  await expect(section.getByTestId("comment-input").first()).toHaveValue(""); // the form is ready again
}

test("a Visitor reads comments and replies, in both languages, and is invited to sign in", async ({ page }) => {
  for (const path of [SEEDED, `/hi${SEEDED}`]) {
    const section = await openDiscussion(page, path);
    await expect(section.getByText("This chapter really helped.")).toBeVisible();
    await expect(section.getByText("Same here, thank you!")).toBeVisible();
    await expect(section.getByText("Seed L.").first()).toBeVisible();
    await expect(section.getByTestId("comment-input")).toHaveCount(0);
    await expect(section.getByRole("link", { name: /Sign in|साइन इन/ })).toBeVisible();
    await expect(section.getByText("A flagged comment waiting for review")).toHaveCount(0);
    // What a Visitor sees differs from a Learner's form, so it gets its own check
    const { violations } = await new AxeBuilder({ page }).include('[data-testid="discussion-loaded"]').analyze();
    expect(violations).toEqual([]);
  }
});

test("a Visitor reads a masterclass's and a lesson's discussion", async ({ page }) => {
  const lesson = await openDiscussion(page, ARTICLE);
  await expect(lesson.getByRole("heading", { level: 2 }).first()).toBeVisible();
  const masterclass = await openDiscussion(page, "/masterclass/thinking-with-shapes");
  await expect(masterclass.getByRole("heading", { level: 2 }).first()).toBeVisible();
});

test("post, reply to a reply, edit and delete", async ({ page }) => {
  await signUpAndVerify(page, "comment");
  const section = await openDiscussion(page, ARTICLE);
  await expect(section.getByText(/Others will see your name as/)).toBeVisible();

  const stamp = Date.now();
  await post(section, `Top ${stamp}`);
  const top = section
    .getByTestId("comment")
    .filter({ hasText: `Top ${stamp}` })
    .first();

  await top.getByRole("button", { name: "Reply" }).first().click();
  await top.getByTestId("comment-input").fill(`Reply ${stamp}`);
  await top.getByTestId("comment-submit").click();
  await expect(top.getByText(`Reply ${stamp}`)).toBeVisible();

  const reply = top.getByTestId("comment").filter({ hasText: `Reply ${stamp}` });
  await reply.getByRole("button", { name: "Reply" }).click();
  await reply.getByTestId("comment-input").fill(`Nested ${stamp}`);
  await reply.getByTestId("comment-submit").click();
  // It joins the same thread, not a third level
  await expect(top.getByTestId("comment").filter({ hasText: `Nested ${stamp}` })).toBeVisible();
  await expect(top.locator('[data-testid="comment"] [data-testid="comment"]')).toHaveCount(0);

  await reply.getByRole("button", { name: "Edit" }).click();
  await reply.getByTestId("comment-input").fill(`Edited ${stamp}`);
  // while editing, the old text is only in the box, so `reply` no longer matches
  await top.getByRole("button", { name: "Save" }).click();
  await expect(top.getByText(`Edited ${stamp}`)).toBeVisible();
  await expect(top.getByText("edited", { exact: false }).first()).toBeVisible();

  page.on("dialog", (dialog) => void dialog.accept());
  await top.getByRole("button", { name: "Delete" }).first().click();
  await expect(section.getByText(`Top ${stamp}`)).toHaveCount(0);
  await expect(section.getByText("Comment deleted").first()).toBeVisible();
  await expect(section.getByText(`Nested ${stamp}`)).toBeVisible();

  // Others see the same after a reload
  const again = await openDiscussion(page, ARTICLE);
  await expect(again.getByText(`Top ${stamp}`)).toHaveCount(0);
  await expect(again.getByText(`Nested ${stamp}`)).toBeVisible();
});

test("the sixth post in a minute is refused and the text stays", async ({ page }) => {
  await signUpAndVerify(page, "comment-limit");
  const section = await openDiscussion(page, ARTICLE);
  const stamp = Date.now();
  for (let n = 1; n <= 5; n++) await post(section, `Limit ${stamp} ${n}`);
  const input = section.getByTestId("comment-input").first();
  await input.fill(`Limit ${stamp} six`);
  await section.getByTestId("comment-submit").first().click();
  await expect(section.getByRole("alert").filter({ hasText: "posting quickly" })).toBeVisible();
  await expect(input).toHaveValue(`Limit ${stamp} six`);
});

test("when comments fail to load, the lesson still works and Retry recovers", async ({ page }) => {
  await page.route("**/api/v1/engagement/lesson/*/comments/**", (route) => route.fulfill({ status: 500, body: "{}" }));
  const section = await openDiscussion(page, ARTICLE);
  await expect(section.getByRole("alert").filter({ hasText: "Couldn't load comments" })).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await page.unroute("**/api/v1/engagement/lesson/*/comments/**");
  await section.getByRole("button", { name: "Try again" }).click();
  await expect(section.getByRole("alert")).toHaveCount(0);
});

test("closed comments can still be read, and the form says they are closed", async ({ page }) => {
  // Editors close comments per page in the admin; the API's answer is what the page goes by
  await page.route("**/api/v1/engagement/course/*/", async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), comments_open: false } });
  });
  await signUpAndVerify(page, "comment-closed");
  const section = await openDiscussion(page, SEEDED);
  await expect(section.getByText("Comments are closed.")).toBeVisible();
  await expect(section.getByText("This chapter really helped.")).toBeVisible();
  await expect(section.getByTestId("comment-input")).toHaveCount(0);
  await expect(section.getByRole("button", { name: "Reply" })).toHaveCount(0);
});

test("the phone layout has a Comments tab that loads the discussion when opened", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await ready(page, ARTICLE);
  await expect(page.getByTestId("discussion-loaded")).toHaveCount(0);
  await page.getByRole("tab", { name: "Comments" }).click();
  await expect(discussion(page).getByTestId("discussion-loaded")).toBeVisible();
});

test("keyboard alone can post, and the discussion has no accessibility violations", async ({ page }) => {
  await signUpAndVerify(page, "comment-a11y");
  const section = await openDiscussion(page, SEEDED);
  const stamp = `Keyboard ${Date.now()}`;
  await section.getByTestId("comment-input").first().focus();
  await page.keyboard.type(stamp);
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(section.getByText(stamp)).toBeVisible();
  const { violations } = await new AxeBuilder({ page }).include('[data-testid="discussion-loaded"]').analyze();
  expect(violations).toEqual([]);
});
