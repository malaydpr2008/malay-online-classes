// Slice 006 US1 (FR-001 to FR-005): the count is hidden at 24 and shown at 25.
// `seed_engagement` gives the two seeded courses below exactly 24 and 25 likes. Only the first test reads
// them: tests run in parallel, so everything that presses Like does it on a lesson. Crossing the threshold
// by pressing is proved in engagement/tests/test_likes.py.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Response, test } from "./helpers/test";
import { PASSWORD, ready, signUpAndVerify } from "./helpers/account";
import { ARTICLE, secondDevice } from "./helpers/progress";

const AT_24 = "/courses/algebra-basics";
const AT_25 = "/courses/python-for-beginners";

function isRemoval(response: Response) {
  return response.url().includes("/me/likes/") && response.request().method() === "DELETE";
}

test("a Visitor sees no count at 24 and sees 25 at 25, on the page and the card", async ({ page }) => {
  await ready(page, AT_24);
  await expect(page.getByTestId("like-course")).toBeEnabled();
  await expect(page.getByTestId("like-count")).toHaveCount(0);

  await ready(page, AT_25);
  await expect(page.getByTestId("like-count")).toContainText("25");

  await ready(page, "/courses");
  const card = (name: string) => page.getByTestId("course-card").filter({ hasText: name }).first();
  await expect(card("Algebra basics").getByTestId("card-like-count")).toHaveCount(0);
  await expect(card("Python for beginners").getByTestId("card-like-count")).toContainText("25");
});

test("like and unlike follow the learner to another device and language", async ({ page, browser }) => {
  const email = await signUpAndVerify(page, "like");
  await ready(page, ARTICLE);
  const like = page.getByTestId("like-lesson");
  await expect(like).toBeEnabled();
  await like.click();
  await expect(like).toHaveAttribute("aria-pressed", "true");

  const { context, page: phone } = await secondDevice(browser, email);
  await ready(phone, `/hi${ARTICLE}`);
  await expect(phone.getByTestId("like-lesson")).toHaveAttribute("aria-pressed", "true");
  await context.close();

  const unliked = page.waitForResponse(isRemoval);
  await like.click();
  await unliked;
  await expect(like).toHaveAttribute("aria-pressed", "false");

  // A double press ends where it started, and the server agrees.
  const removed = page.waitForResponse(isRemoval);
  await like.dblclick();
  await removed;
  await expect(like).toHaveAttribute("aria-pressed", "false");
  await ready(page, ARTICLE);
  await expect(page.getByTestId("like-lesson")).toBeEnabled();
  await expect(page.getByTestId("like-lesson")).toHaveAttribute("aria-pressed", "false");
});

test("a Visitor who presses Like signs in and comes back with it applied", async ({ page }) => {
  const email = await signUpAndVerify(page, "like-visitor");
  // let the signed-in page finish its requests first: a late answer could set the session cookie again
  // after the clear, and the Like then went through as signed in (seen in CI, 2026-12-07)
  await page.waitForLoadState("networkidle");
  await page.context().clearCookies();
  await ready(page, ARTICLE);
  await expect(page.getByTestId("like-lesson")).toBeEnabled();
  await page.getByTestId("like-lesson").click();
  await expect(page).toHaveURL(/\/auth\/login\?next=/);
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).first().click();
  await expect(page).toHaveURL(new RegExp(`${ARTICLE}$`), { timeout: 15_000 });
  await expect(page.getByTestId("like-lesson")).toHaveAttribute("aria-pressed", "true");
});

test("the like button has no accessibility violations", async ({ page }) => {
  await ready(page, AT_25);
  await expect(page.getByTestId("like-count")).toBeVisible();
  const { violations } = await new AxeBuilder({ page }).include('[data-testid="like-course"]').analyze();
  expect(violations).toEqual([]);
});
