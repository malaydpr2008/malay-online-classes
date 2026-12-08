// Slice 018d US1/US2: content written in one language is public in both (seeded by `seed_courses --hindi-only`
// and `seed_qa --hindi-only`).
import { ready } from "./helpers/account";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

const HINDI_COURSE = "/courses/hindi-sample-course";
const MIXED_COURSE = "/courses/mixed-sample";
const HINDI_QUESTION = "/answers/hindi-sample-question";
const QUESTION_TITLE = "क्या केवल हिंदी में लिखा प्रश्न सबको दिखता है?";

test("a Hindi-only page opens in English with a notice and lang=hi content", async ({ page }) => {
  const response = await page.goto("/hindi-sample");
  expect(response?.status()).toBe(200);
  await expect(page.getByTestId("fallback-notice")).toHaveText(en.cms.onlyIn.hi);
  await expect(page.locator("[data-page-type][lang='hi']")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: "केवल हिंदी पेज" })).toBeVisible();
  const canonical = await page.locator('link[rel="canonical"]').getAttribute("href");
  expect(canonical).toMatch(/\/hi\/hindi-sample$/);
});

test("the same page in Hindi has no notice", async ({ page }) => {
  expect((await page.goto("/hi/hindi-sample"))?.status()).toBe(200);
  await expect(page.getByRole("heading", { level: 1, name: "केवल हिंदी पेज" })).toBeVisible();
  await expect(page.getByTestId("fallback-notice")).toHaveCount(0);
});

test("an English-only page opens in Hindi with a notice", async ({ page }) => {
  expect((await page.goto("/hi/english-sample"))?.status()).toBe(200);
  await expect(page.getByTestId("fallback-notice")).toHaveText(hi.cms.onlyIn.en);
  await expect(page.locator("[data-page-type][lang='en']")).toBeVisible();
});

test("the catalog lists the Hindi-only course with its language badge", async ({ page }) => {
  await page.goto("/courses?subject=kala");
  const card = page.getByTestId("course-card").filter({ hasText: "केवल हिंदी कोर्स" });
  await expect(card).toHaveCount(1);
  await expect(card).toHaveAttribute("lang", "hi");
  await expect(card.getByText(en.cms.languageBadge.hi, { exact: true })).toBeVisible();
});

for (const prefix of ["", "/hi"]) {
  test(`the Hindi-only course and its lesson open at ${prefix || "/"}`, async ({ page }) => {
    expect((await page.goto(`${prefix}${HINDI_COURSE}`))?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1, name: "केवल हिंदी कोर्स" })).toBeVisible();
    await expect(page.getByTestId("fallback-notice")).toHaveCount(prefix ? 0 : 1);
    expect((await page.goto(`${prefix}${HINDI_COURSE}/path-1`))?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1, name: "पाठ 1" })).toBeVisible();
  });
}

test("a mixed course shows the Hindi-only lesson in its place, with the badge", async ({ page }) => {
  await page.goto(MIXED_COURSE);
  const rows = page.locator("section[aria-labelledby='curriculum'] li");
  await expect(rows).toHaveCount(3);
  await expect(rows.nth(1)).toContainText("केवल हिंदी पाठ");
  await expect(rows.nth(1).getByText(en.cms.languageBadge.hi, { exact: true })).toBeVisible();
  await expect(rows.nth(0)).not.toContainText(en.cms.languageBadge.hi);
  await rows.nth(1).getByRole("link").click();
  await expect(page).toHaveURL(`${MIXED_COURSE}/hindi-only-lesson`);
  await expect(page.getByTestId("fallback-notice")).toHaveText(en.cms.onlyIn.hi);
  await expect(page.locator('a[rel="next"]')).toHaveAttribute("href", `${MIXED_COURSE}/lesson-2`);
});

test("/answers lists the Hindi-only Question with its language badge", async ({ page }) => {
  await page.goto("/answers");
  const card = page.getByTestId("question-card").filter({ hasText: QUESTION_TITLE });
  await expect(card).toHaveCount(1);
  await expect(card).toHaveAttribute("lang", "hi");
  await expect(card.getByText(en.cms.languageBadge.hi, { exact: true })).toBeVisible();
});

for (const prefix of ["", "/hi"]) {
  test(`the Hindi-only Question opens at ${prefix || "/"}`, async ({ page }) => {
    expect((await page.goto(`${prefix}${HINDI_QUESTION}`))?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1, name: QUESTION_TITLE })).toBeVisible();
    if (prefix) await expect(page.getByTestId("fallback-notice")).toHaveCount(0);
    else await expect(page.getByTestId("fallback-notice")).toHaveText(en.cms.onlyIn.hi);
  });
}

test("search finds the Hindi-only Question from the English dialog", async ({ page }) => {
  await ready(page, "/answers");
  await page.locator("[data-search-trigger]").click();
  const dialog = page.locator("dialog[open][data-search-dialog]");
  await expect(dialog).toBeVisible();
  await dialog.getByRole("combobox").fill("हिंदी में लिखा प्रश्न");
  const answers = dialog.getByRole("group", { name: en.search.groupAnswers });
  await expect(answers.getByRole("option", { name: new RegExp(QUESTION_TITLE.slice(0, 12)) })).toBeVisible();
});
