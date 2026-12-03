// Slice 007 US1 + US2 (FR-001 to FR-009): a seeded video answer plays in English and Hindi, and
// /answers filters, sorts, searches and loads more with shareable addresses. Data: `seed_qa`
// (30 Questions, demo-q01 has 25 likes and a Hindi version). Needs the compose.ci.yml stack.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { ready } from "./helpers/account";
import { stubYouTube } from "./helpers/progress";

/** WCAG 2.x A/AA, serious or critical: the project's convention (account-a11y.spec.ts). */
async function seriousViolations(page: import("@playwright/test").Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  return results.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.id}: ${v.nodes[0]?.target}`);
}

const QUESTION = "/answers/demo-q01";

test("a video answer plays in both languages, with its likes and related questions", async ({ page }) => {
  // The seeded answer's YouTube ID is made up: real YouTube says "not found" (fast on GitHub's runners), so it
  // is stubbed like the other playback specs and the test proves our player starts, not YouTube's catalogue.
  await stubYouTube(page);
  await ready(page, QUESTION);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("What is a fraction, really?");
  await expect(page.getByTestId("like-count")).toContainText("25");
  await expect(page.getByRole("heading", { name: en.qa.writtenAnswer })).toBeVisible();
  const related = page.getByRole("region", { name: en.qa.related }).getByTestId("question-card");
  await expect(related).toHaveCount(4);
  await page.getByRole("button", { name: /play/i }).first().click();
  await expect
    .poll(() => page.evaluate(() => Boolean((window as unknown as { __yt?: { player?: object } }).__yt?.player)))
    .toBe(true);
  await expect(page.getByText(en.video.unavailable)).toHaveCount(0);

  await ready(page, `/hi${QUESTION}`);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("भिन्न असल में क्या है?");
  await expect(page.getByRole("link", { name: hi.qa.breadcrumb }).first()).toBeVisible();
  for (const theme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: theme });
    await ready(page, `/hi${QUESTION}`); // reload: axe must not read colours mid-transition
    expect(await seriousViolations(page), theme).toEqual([]);
  }
});

test("unknown answers are 404", async ({ page }) => {
  expect((await page.goto("/answers/no-such-answer-e2e"))?.status()).toBe(404);
});

test("the list filters, sorts and loads more with shareable addresses", async ({ page }) => {
  await ready(page, "/answers");
  const cards = page.getByTestId("question-card");
  await expect(cards).toHaveCount(12);
  // 30 seeded; qa-suggestion.spec.ts may publish one more while this runs in parallel
  const total = Number((await page.getByRole("status").first().textContent())?.match(/\d+/)?.[0]);
  expect(total).toBeGreaterThanOrEqual(30);

  await page.getByRole("navigation", { name: en.qa.sortLabel }).getByRole("link", { name: en.qa.sortLiked }).click();
  await expect(page).toHaveURL(/sort=liked/);
  await expect(cards.first()).toContainText("What is a fraction, really?");
  await expect(cards.first().getByTestId("card-like-count")).toContainText("25");

  await page.getByRole("navigation", { name: en.qa.sortLabel }).getByRole("link", { name: en.qa.sortNewest }).click();
  await page.getByRole("link", { name: en.qa.loadMore }).click();
  await expect(page).toHaveURL(/page=2/);
  await expect(cards).toHaveCount(24);

  await page.getByRole("navigation", { name: en.qa.tagFilter }).getByRole("link", { name: "NCERT" }).click();
  await expect(page).toHaveURL(/tag=ncert/);
  await expect(page).not.toHaveURL(/page=/);
  await expect(page.getByRole("status").first()).toHaveText(/20 answers/);

  expect(await seriousViolations(page)).toEqual([]);
});

test("word search works in English and Hindi, and an empty result invites a question", async ({ page }) => {
  await ready(page, "/answers");
  await page.getByLabel(en.qa.searchLabel).fill("photosynthesis");
  await page.getByRole("button", { name: en.qa.searchSubmit }).click();
  await expect(page).toHaveURL(/q=photosynthesis/);
  await expect(page.getByTestId("question-card").first()).toContainText("photosynthesis");

  await ready(page, `/hi/answers?q=${encodeURIComponent("भिन्न")}`);
  await expect(page.getByTestId("question-card").first()).toContainText("भिन्न");

  await ready(page, "/answers?q=volcanoes");
  await expect(page.getByText(en.qa.emptyResults)).toBeVisible();
  await page.getByRole("main").getByRole("link", { name: en.qa.ask }).last().click();
  await expect(page).toHaveURL(/\/answers\/ask$/);
});

test("the header and the home page lead to answers", async ({ page }) => {
  await ready(page, "/");
  await expect(page.getByRole("heading", { name: "Latest video answers" })).toBeVisible();
  await expect(page.getByTestId("question-card")).toHaveCount(4);
  await page.getByRole("link", { name: en.blocks.qa.seeAll }).click();
  await expect(page).toHaveURL(/\/answers$/);
  await expect(page.getByTestId("coming-soon")).toHaveCount(0);
});
