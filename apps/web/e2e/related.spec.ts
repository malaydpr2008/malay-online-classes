// Slice 010 US5 (FR-019 to FR-022): course pages fill "Related courses" with similar courses after the
// Editor's choices; a lesson lists answered Questions about its topic when one is close enough.
// Data: seed_courses + seed_qa. Needs the compose.ci.yml stack.
import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { ready } from "./helpers/account";

test("a course page shows related courses, never itself", async ({ page }) => {
  await ready(page, "/courses/algebra-basics");
  const related = page.getByRole("region", { name: en.course.related });
  await expect(related).toBeVisible();
  const titles = await related.getByRole("heading", { level: 3 }).allTextContents();
  expect(titles.length).toBeGreaterThan(0);
  expect(titles.length).toBeLessThanOrEqual(4);
  expect(titles).not.toContain("Algebra basics");
});

test("a lesson lists answers about its topic, and only close ones", async ({ page }) => {
  await ready(page, "/courses/algebra-basics/what-is-a-variable");
  const answers = page.getByRole("region", { name: en.qa.lessonAnswers });
  await expect(answers.getByRole("link", { name: /variable/i }).first()).toBeVisible();
  expect(await answers.getByRole("link").count()).toBeLessThanOrEqual(3);

  await ready(page, "/courses/python-for-beginners/hello-world");
  await expect(page.getByRole("region", { name: en.qa.lessonAnswers })).toHaveCount(0);
});
