// Slice 005 US5 (FR-025, FR-026): saving courses and lessons.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { PASSWORD, ready, signUpAndVerify } from "./helpers/account";
import { ARTICLE, secondDevice } from "./helpers/progress";

const COURSE = "/courses/algebra-basics";

test("save a course and a lesson; they reach My Learning and another device; unsave", async ({ page, browser }) => {
  const email = await signUpAndVerify(page, "save");
  await ready(page, COURSE);
  const saveCourse = page.getByTestId("save-course");
  await expect(saveCourse).toHaveAttribute("aria-pressed", "false");
  await saveCourse.click();
  await expect(saveCourse).toHaveAttribute("aria-pressed", "true");
  await expect(saveCourse).toHaveText("Saved");

  await ready(page, ARTICLE);
  await page.getByTestId("save-lesson").dblclick(); // a double press ends on not saved, and never errors
  await page.getByTestId("save-lesson").click();
  await expect(page.getByTestId("save-lesson")).toHaveAttribute("aria-pressed", "true");

  const { context, page: phone } = await secondDevice(browser, email);
  await ready(phone, "/me/learning");
  const saved = phone.getByTestId("learning-saved");
  await expect(saved.getByRole("heading", { name: "Algebra basics" }).first()).toBeVisible();
  await expect(saved.getByRole("link", { name: "What is a variable?" })).toBeVisible();

  await ready(phone, COURSE);
  await expect(phone.getByTestId("save-course")).toHaveAttribute("aria-pressed", "true");
  await phone.getByTestId("save-course").click();
  await expect(phone.getByTestId("save-course")).toHaveAttribute("aria-pressed", "false");
  await context.close();

  await ready(page, COURSE);
  await expect(page.getByTestId("save-course")).toHaveAttribute("aria-pressed", "false");
});

test("a Visitor who presses Save signs in and comes back with it saved", async ({ page }) => {
  const email = await signUpAndVerify(page, "save-visitor");
  await page.context().clearCookies();
  await ready(page, COURSE);
  await page.getByTestId("save-course").click();
  await expect(page).toHaveURL(/\/auth\/login\?next=/);
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).first().click();
  await expect(page).toHaveURL(new RegExp(`${COURSE}$`), { timeout: 15_000 });
  await expect(page.getByTestId("save-course")).toHaveAttribute("aria-pressed", "true");
  await ready(page, "/me/learning");
  await expect(page.getByTestId("learning-saved").getByRole("heading", { name: "Algebra basics" })).toBeVisible();
});

test("a server refusal puts the button back, with a message", async ({ page }) => {
  await signUpAndVerify(page, "save-fail");
  await page.route("**/api/v1/me/bookmarks/**", (route) => route.fulfill({ status: 500, body: "{}" }));
  await ready(page, COURSE);
  await page.getByTestId("save-course").click();
  await expect(page.getByRole("alert").filter({ hasText: "Couldn't save" })).toBeVisible();
  await expect(page.getByTestId("save-course")).toHaveAttribute("aria-pressed", "false");
});

test("the Save control passes axe, in Hindi too", async ({ page }) => {
  await ready(page, `/hi${COURSE}`);
  await expect(page.getByTestId("save-course")).toHaveText("सहेजें");
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(serious.map((v) => v.id)).toEqual([]);
});
