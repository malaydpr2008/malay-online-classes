// Slice 010 US3 (FR-014 to FR-016): typing in the catalog's search field narrows the grid in place,
// keeps focus, puts the words in the address and combines with filters; a shared address shows the
// same view; /answers searches the same way. Data: seed_courses + seed_qa. Needs the compose.ci.yml stack.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { ready } from "./helpers/account";

test("typing narrows the catalog in place, with a typo, and the address can be shared", async ({ page, browser }) => {
  await ready(page, "/courses");
  const field = page.getByRole("searchbox", { name: en.catalog.searchLabel });
  await field.click();
  await field.pressSequentially("pyhton", { delay: 30 });
  await expect(page).toHaveURL(/\/courses\?q=pyhton$/);
  await expect(page.getByRole("heading", { name: /Python for beginners/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: /Algebra basics/ })).toHaveCount(0);
  await expect(field).toBeFocused(); // no page load happened
  await expect(field).toHaveValue("pyhton");

  const shared = await browser.newPage();
  await ready(shared, page.url());
  await expect(shared.getByRole("heading", { name: /Python for beginners/ })).toBeVisible();
  await expect(shared.getByRole("searchbox", { name: en.catalog.searchLabel })).toHaveValue("pyhton");
  await shared.close();
});

test("search words combine with a subject filter and a sort", async ({ page }) => {
  await ready(page, "/courses?q=python&subject=mathematics");
  await expect(page.getByRole("heading", { name: /Python for beginners/ })).toHaveCount(0);
  await ready(page, "/courses?q=python&sort=newest");
  await expect(page.getByRole("heading", { name: /Python for beginners/ })).toBeVisible();
  const sort = page.locator("select[name=sort]").first(); // on phones it sits in the closed filters drawer
  await expect(sort).toHaveValue("newest");
  await expect(sort.locator("option", { hasText: en.catalog.sort.relevance })).toHaveCount(1);
});

test("Enter loads the results page without the script too", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("/courses");
  await page.getByRole("searchbox", { name: en.catalog.searchLabel }).fill("variables");
  await page.getByRole("searchbox", { name: en.catalog.searchLabel }).press("Enter");
  await expect(page).toHaveURL(/q=variables/);
  await expect(page.getByRole("heading", { name: /Algebra basics|Python for beginners/ }).first()).toBeVisible();
  await context.close();
});

test("/answers: a Hindi query swaps the results in place", async ({ page }) => {
  await ready(page, "/hi/answers");
  const field = page.locator("#answers-q");
  await field.click();
  await field.pressSequentially("भिन्न", { delay: 30 });
  await expect(page).toHaveURL(/\/hi\/answers\?q=/);
  await expect(page.getByTestId("question-card").first()).toBeVisible();
  await expect(field).toBeFocused();
  for (const theme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: theme });
    await ready(page, "/courses?q=python");
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
    const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(
      serious.map((v) => `${v.id}: ${v.nodes[0]?.target}`),
      theme,
    ).toEqual([]);
  }
});
