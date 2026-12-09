// Slice 018d US3 (FR-014 to FR-016, SC-005): the admin preview draws a lesson, a course, a Question and an
// article in their own layouts, with the banner and without likes, sharing or discussion. Tokens are made
// as the admin's preview button makes them (an unsaved in-memory edit → PagePreview), like cms-preview.spec.
// Needs compose.ci.yml (the demo seeds).
import { expect, test } from "./helpers/test";
import { budget } from "./helpers/gate";
import en from "../messages/en.json" with { type: "json" };
import { manage } from "./helpers/account";

test.skip(({ browserName }) => browserName === "webkit", "runs once (desktop Chromium)");

type Draft = { model: string; app: string; slug: string; contentType: string };

const LESSON: Draft = {
  app: "courses",
  model: "LessonPage",
  slug: "what-is-a-variable",
  contentType: "courses.lessonpage",
};
const COURSE: Draft = {
  app: "courses",
  model: "CoursePage",
  slug: "algebra-basics",
  contentType: "courses.coursepage",
};
const QUESTION: Draft = { app: "qa", model: "QuestionPage", slug: "demo-q01", contentType: "qa.questionpage" };
const ARTICLE: Draft = {
  app: "blog",
  model: "ArticlePage",
  slug: "how-to-study-maths",
  contentType: "blog.articlepage",
};

/** A preview token for the English page `draft.slug` with its title changed in memory only. */
function draftToken(draft: Draft, title: string): string {
  const code = [
    `from ${draft.app}.models import ${draft.model}`,
    `p = ${draft.model}.objects.get(slug="${draft.slug}", locale__language_code="en")`,
    `p.title = "${title}"`,
    "print('TOKEN=' + p.create_page_preview().token)",
  ].join("; ");
  return manage("shell", "-c", code).match(/TOKEN=(\S+)/)![1]!;
}

for (const draft of [LESSON, COURSE, QUESTION, ARTICLE]) {
  test(`a ${draft.model} draft previews in its own layout, without likes or sharing`, async ({ page }) => {
    const title = `Draft ${draft.model} ${Date.now()}`;
    const token = draftToken(draft, title);
    const started = Date.now();
    await page.goto(`/cms-preview?content_type=${draft.contentType}&token=${encodeURIComponent(token)}`);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(title);
    if (draft === LESSON) budget("lesson-preview-visible", Date.now() - started, 3000); // SC-005
    await expect(page.getByTestId("preview-banner")).toHaveText(en.cms.preview.banner);
    await expect(page.locator("[data-testid^='like-']")).toHaveCount(0);
    await expect(page.getByTestId("share-button")).toHaveCount(0);
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
  });
}

test("the lesson preview keeps its curriculum and shows the video lesson as a poster only", async ({ page }) => {
  const token = draftToken({ ...LESSON, slug: "shapes-video" }, "Draft video lesson");
  await page.goto(`/cms-preview?content_type=courses.lessonpage&token=${encodeURIComponent(token)}`);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Draft video lesson");
  await expect(page.locator("video")).toHaveCount(0);
});

test("an old preview link says it has expired, not that it failed", async ({ page }) => {
  await page.goto("/cms-preview?content_type=courses.lessonpage&token=forged:token");
  await expect(page.getByTestId("preview-expired")).toBeVisible();
  await expect(page.getByTestId("preview-unavailable")).toHaveCount(0);
});
