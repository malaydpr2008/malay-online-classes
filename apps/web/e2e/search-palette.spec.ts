// Slice 010 US1 (FR-008 to FR-013, SC-005, SC-008): the search dialog opens from the header icon and the
// `/` key on any page, lists grouped results, works with the keyboard, closes back to the page, and is
// not downloaded before first use. `/search` works without JavaScript. Data: seed_courses + the
// search index built at API start (compose.ci.yml). Needs the compose.ci.yml stack.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "./helpers/test";
import { budget, slow } from "./helpers/gate";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { ready } from "./helpers/account";

async function seriousViolations(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  return results.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.id}: ${v.nodes[0]?.target}`);
}

const dialog = (page: Page) => page.locator("dialog[open][data-search-dialog]");
const trigger = (page: Page) => page.locator("[data-search-trigger]");

test("the icon opens the dialog over the page; results open with the keyboard", async ({ page }) => {
  const searchRequests: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/v1/search/")) searchRequests.push(request.url());
  });
  await ready(page, "/courses");
  const scriptsBefore = await page.evaluate(() => performance.getEntriesByType("resource").map((e) => e.name));
  expect(searchRequests).toEqual([]);

  await trigger(page).click();
  await expect(dialog(page)).toBeVisible();
  await expect(page).toHaveURL(/\/search$/);
  await expect(page.getByRole("heading", { level: 1 })).toBeAttached(); // the catalog is still underneath
  const input = dialog(page).getByRole("combobox");
  await expect(input).toBeFocused();
  // the dialog's code was not on the page before it opened (FR-011)
  const scriptsAfter = await page.evaluate(() => performance.getEntriesByType("resource").map((e) => e.name));
  expect(scriptsAfter.filter((name) => name.endsWith(".js") && !scriptsBefore.includes(name)).length).toBeGreaterThan(
    0,
  );

  await input.fill("variable");
  const lessons = dialog(page).getByRole("group", { name: en.search.groupLessons });
  await expect(lessons.getByRole("option", { name: /What is a variable\?/ })).toBeVisible();
  await expect(dialog(page).getByRole("status")).toContainText(/result/);
  // the first ↓ highlights the first option overall (groups run courses, lessons, answers, paths)
  const names = await dialog(page).getByRole("option").allTextContents();
  const target = names.findIndex((name) => name.includes("What is a variable?"));
  for (let n = 0; n <= target; n += 1) await input.press("ArrowDown");
  await expect(input).toHaveAttribute("aria-activedescendant", /.+/);
  await input.press("Enter");
  await expect(page).toHaveURL(/\/courses\/algebra-basics\/what-is-a-variable$/);
  await expect(dialog(page)).toHaveCount(0); // the slot is empty after a client navigation
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("What is a variable?");
});

test("/ opens the dialog; Escape and Back close it and focus returns to the icon", async ({ page }) => {
  await ready(page, "/courses/algebra-basics/what-is-a-variable");
  await page.locator("body").press("/");
  await expect(dialog(page)).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dialog(page)).toHaveCount(0);
  await expect(page).toHaveURL(/what-is-a-variable$/);
  await expect(trigger(page)).toBeFocused();

  await page.keyboard.press("Control+k");
  await expect(dialog(page)).toBeVisible();
  await page.goBack();
  await expect(dialog(page)).toHaveCount(0);
  await expect(page).toHaveURL(/what-is-a-variable$/);
});

test("Hindi: labels, results and links in Hindi; See all opens the results page", async ({ page }) => {
  await ready(page, "/hi");
  await trigger(page).click();
  const input = dialog(page).getByRole("combobox");
  await expect(input).toHaveAttribute("placeholder", hi.search.placeholder);
  await input.fill("बीजगणित");
  const courses = dialog(page).getByRole("group", { name: hi.search.groupCourses });
  await expect(courses.getByRole("option", { name: /बीजगणित की बुनियाद/ })).toBeVisible();
  await dialog(page).getByRole("option", { name: hi.search.seeAll }).click();
  await expect(page).toHaveURL(/\/hi\/search\?q=/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("बीजगणित");
  await expect(page.locator("dialog[open]")).toHaveCount(0); // a full page, not the dialog
  const link = page.getByRole("link", { name: /बीजगणित की बुनियाद/ }).first();
  await expect(link).toHaveAttribute("href", "/hi/courses/algebra-basics");
});

test("a typo still finds the lesson; nothing found offers browsing", async ({ page }) => {
  await ready(page, "/");
  await trigger(page).click();
  const input = dialog(page).getByRole("combobox");
  await input.fill("variabel");
  await expect(dialog(page).getByRole("option", { name: /What is a variable\?/ })).toBeVisible();
  await input.fill("qqxqqzz");
  await expect(dialog(page).getByText(en.search.empty.replace("{query}", "qqxqqzz"))).toBeVisible();
  await expect(dialog(page).getByRole("link", { name: en.search.browseCourses })).toBeVisible();
});

test("recent searches stay on this device and can be cleared", async ({ page }) => {
  await ready(page, "/");
  await trigger(page).click();
  const input = dialog(page).getByRole("combobox");
  await input.fill("python");
  await expect(dialog(page).getByRole("option").first()).toBeVisible();
  await input.press("ArrowDown");
  await input.press("Enter");
  await expect(page).toHaveURL(/python-for-beginners/);
  await trigger(page).click();
  await expect(dialog(page).getByRole("option", { name: "python" })).toBeVisible();
  await dialog(page).getByRole("button", { name: en.search.clearRecent }).click();
  await expect(dialog(page).getByRole("option")).toHaveCount(0);
});

test("the results page works without JavaScript", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("/");
  await page.locator("[data-search-trigger]").click();
  await expect(page).toHaveURL(/\/search$/);
  await page.getByRole("combobox").fill("variable");
  await page.getByRole("button", { name: en.search.submit }).click();
  await expect(page).toHaveURL(/\/search\?q=variable/);
  await expect(page.getByRole("link", { name: /What is a variable\?/ })).toBeVisible();
  await page.getByRole("link", { name: en.search.groupLessons }).click();
  await expect(page).toHaveURL(/kind=lesson/);
  await expect(page.getByRole("link", { name: /What is a variable\?/ })).toBeVisible();
  await context.close();
});

test("phones get a full-screen dialog; the tab bar is unchanged", async ({ browser }) => {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  const page = await context.newPage();
  await ready(page, "/");
  await expect(page.getByTestId("mobile-tab-bar").getByRole("link")).toHaveCount(4);
  await trigger(page).click();
  const box = await dialog(page).boundingBox();
  expect(box?.width).toBeGreaterThanOrEqual(389);
  expect(box?.height).toBeGreaterThanOrEqual(800);
  await context.close();
});

test("SC-005: under phone throttling the dialog is ready within 1 s and results follow within 0.5 s", async ({
  browser,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "CPU and network throttling need the Chrome DevTools Protocol");
  const opens: number[] = [];
  const results: number[] = [];
  // Five cold opens, judged by the second fastest. The suite runs two workers on one runner, so a
  // heavy test next door can only add time, never remove it: the median of three failed whenever two
  // runs landed beside one (1,132 ms against ~700 ms alone, 2026-12-07). One lucky run can't pass it.
  for (let run = 0; run < 5; run += 1) {
    const context = await browser.newContext(); // a first open each time: nothing cached
    const page = await context.newPage();
    await ready(page, "/");
    await page.waitForLoadState("networkidle"); // the header's own prefetches have finished
    const cdp = await context.newCDPSession(page);
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      latency: 150, // Lighthouse's "Slow 4G": 150 ms RTT, 1.6 Mbit/s down, 750 kbit/s up
      downloadThroughput: (1.6 * 1024 * 1024) / 8,
      uploadThroughput: (750 * 1024) / 8,
    });
    const clicked = Date.now();
    await trigger(page).click();
    await expect(dialog(page).getByRole("combobox")).toBeFocused({ timeout: slow(5000) });
    opens.push(Date.now() - clicked);
    await dialog(page).getByRole("combobox").pressSequentially("variable", { delay: 40 });
    const typed = Date.now();
    await expect(dialog(page).getByRole("option", { name: /What is a variable\?/ })).toBeVisible({
      timeout: slow(5000),
    });
    results.push(Date.now() - typed);
    await context.close();
  }
  const secondFastest = (values: number[]) => [...values].sort((a, b) => a - b)[1]!;
  console.log(`SC-005 open ${opens.join("/")} ms, results ${results.join("/")} ms after the last key`);
  budget("search-open", secondFastest(opens), 1000);
  budget("search-results", secondFastest(results), 500 + 150); // the 150 ms debounce counts from the last key
});

test("search is accessible in both themes and languages", async ({ page }) => {
  for (const locale of ["", "/hi"]) {
    for (const theme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme: theme });
      await ready(page, `${locale}/search?q=variable`);
      expect(await seriousViolations(page), `${locale} ${theme} page`).toEqual([]);
      await ready(page, `${locale}/courses`);
      await trigger(page).click();
      await dialog(page).getByRole("combobox").fill("variable");
      await expect(dialog(page).getByRole("option").first()).toBeVisible();
      expect(await seriousViolations(page), `${locale} ${theme} dialog`).toEqual([]);
    }
  }
});
