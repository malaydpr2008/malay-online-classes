// Slice 018 US1: the blog list, numbered pages and the article reader (seeded by `seed_blog`).
import { ready, signUpAndVerify } from "./helpers/account";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

const ARTICLE = "/blog/how-to-study-maths";

test("blog: featured article, categories, 12 cards and numbered pages", async ({ page }) => {
  await page.goto("/blog");
  await expect(page.getByRole("heading", { level: 1, name: "Blog" })).toBeVisible();
  await expect(page.getByRole("link", { name: "How to study maths every day" }).first()).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Categories" }).getByRole("link")).not.toHaveCount(0);
  await expect(page.getByTestId("article-card")).toHaveCount(12); // featured + 11 latest
  const pages = page.getByRole("navigation", { name: "Pages" });
  await expect(pages.getByRole("link", { name: "Page 1" })).toHaveAttribute("aria-current", "page");
  await pages.getByRole("link", { name: "Page 2" }).click();
  await expect(page).toHaveURL("/blog/page/2");
  await expect(page.getByRole("heading", { level: 1, name: "Blog – page 2" })).toBeVisible();
  await expect(page.getByTestId("article-card")).toHaveCount(12);
});

test("blog: page 1 is /blog, unknown pages are 404", async ({ page }) => {
  await page.goto("/blog/page/1");
  await expect(page).toHaveURL("/blog");
  expect((await page.goto("/blog/page/999"))?.status()).toBe(404);
  expect((await page.goto("/blog/page/abc"))?.status()).toBe(404);
  expect((await page.goto("/blog/no-such-article"))?.status()).toBe(404);
});

test("blog: a category list keeps its own pages", async ({ page }) => {
  await page.goto("/blog/category/maths");
  await expect(page.getByRole("heading", { level: 1, name: "Articles in Maths" })).toBeVisible();
  await expect(page.getByTestId("article-card")).not.toHaveCount(0);
});

test("article: header facts, cover, contents and text size", async ({ page, isMobile }) => {
  await page.goto(ARTICLE);
  await expect(page.getByRole("heading", { level: 1, name: "How to study maths every day" })).toBeVisible();
  await expect(page.getByText(/^Published /)).toBeVisible();
  await expect(page.getByText(/min read$/).first()).toBeVisible();
  await expect(page.locator("figure img").first()).toHaveAttribute("alt", "A desk with books");
  const data = JSON.parse((await page.locator('script[type="application/ld+json"]').textContent()) ?? "[]");
  expect(data[0]["@type"]).toBe("BlogPosting");
  expect(data[0].author.length).toBeGreaterThan(0);

  if (isMobile) await page.locator("summary", { hasText: "On this page" }).click();
  const contents = page.getByRole("navigation", { name: "On this page" }).filter({ visible: true });
  await contents.getByRole("link", { name: "Next step" }).first().click();
  await expect(page).toHaveURL(/#next-step$/);

  await page.getByRole("button", { name: "Larger text" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-reader-size", "lg");
  await expect(page.getByRole("link", { name: "Asha Verma" }).first()).toBeVisible();
});

test("article: no contents without headings", async ({ page }) => {
  await page.goto("/blog/a-short-note-on-rest");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "On this page" })).toHaveCount(0);
});

test("article: a Hindi-only article in English shows a notice and is canonical in Hindi", async ({ page }) => {
  await page.goto("/blog/hindi-padhne-ki-aadat");
  await expect(page.getByTestId("fallback-notice")).toHaveText("This article is available only in Hindi.");
  await expect(page.getByRole("heading", { level: 1 })).toHaveAttribute("lang", "hi");
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", /\/hi\/blog\/hindi-padhne-ki-aadat$/);
  await expect(page.locator('link[rel="alternate"][hreflang]')).toHaveCount(0); // one version only
  await page.goto("/hi/blog/hindi-padhne-ki-aadat");
  await expect(page.getByTestId("fallback-notice")).toHaveCount(0);
});

test("a bilingual article has hreflang for both versions and its body in the page language", async ({ page }) => {
  await page.goto("/hi/blog/how-to-study-maths");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("रोज़ गणित कैसे पढ़ें");
  await expect(page.locator('link[rel="alternate"][hreflang]')).toHaveCount(3); // en, hi, x-default
  await expect(page.getByTestId("fallback-notice")).toHaveCount(0);
});

test("each list shows the other language's articles with a language badge", async ({ page }) => {
  await page.goto("/hi/blog");
  await expect(page.getByRole("heading", { level: 1, name: "ब्लॉग" })).toBeVisible();
  await expect(page.getByTestId("article-card").getByText("English", { exact: true }).first()).toBeVisible();
  await page.goto("/blog/category/study-tips");
  const hindiOnly = page.getByTestId("article-card").filter({ hasText: "पढ़ने की आदत कैसे बनाएँ" });
  await expect(hindiOnly.getByText("हिंदी", { exact: true })).toHaveAttribute("lang", "hi");
});

// Owner, 2026-12-08: no article drops out for language. Each feed lists every article once, in the
// reader's language where it exists, else the other one (the seed has fewer than 50 articles).
test("feeds: each language lists every article, falling back to the other language", async ({ page }) => {
  for (const [path, language, own, other] of [
    ["/blog/feed.xml", "en", "Why fractions matter", "पढ़ने की आदत कैसे बनाएँ"],
    ["/hi/blog/feed.xml", "hi", "पढ़ने की आदत कैसे बनाएँ", "Why fractions matter"],
  ] as const) {
    const response = await page.request.get(path);
    expect(response.headers()["content-type"]).toContain("application/rss+xml");
    const xml = await response.text();
    const items = await page.evaluate((text) => {
      const doc = new DOMParser().parseFromString(text, "application/xml");
      return [...doc.querySelectorAll("item > title")].map((node) => node.textContent);
    }, xml);
    expect(items.length).toBeGreaterThan(5);
    expect(items.length).toBeLessThanOrEqual(50);
    expect(items).toContain(own);
    expect(items).toContain(other); // only in the other language: it stands in
    expect(xml).toContain(`<language>${language}</language>`);
  }
  await page.goto("/blog");
  await expect(page.locator('link[rel="alternate"][type="application/rss+xml"]')).toHaveAttribute(
    "href",
    /\/blog\/feed\.xml$/,
  );
});

test("a Visitor is invited to sign in; a reader likes and comments on an article", async ({ page }) => {
  const path = "/blog/why-fractions-matter";
  await ready(page, path);
  const discussion = page.getByTestId("discussion");
  await discussion.scrollIntoViewIfNeeded();
  await expect(discussion.getByTestId("discussion-loaded")).toBeVisible();
  await expect(discussion.getByRole("link", { name: /Sign in/ })).toBeVisible();

  await signUpAndVerify(page, "blog-reader", "Blog Reader");
  await ready(page, path);
  const like = page.getByTestId("like-article");
  await like.click();
  await expect(like).toHaveAttribute("aria-pressed", "true");
  const text = `Thanks for this article ${Date.now()}`;
  await discussion.scrollIntoViewIfNeeded();
  await discussion.getByTestId("comment-input").first().fill(text);
  await discussion.getByTestId("comment-submit").first().click();
  await expect(discussion.getByTestId("comment-text").filter({ hasText: text })).toBeVisible();
});

// T044: the CI stack publishes the blog (seed_blog). Hiding while it is a draft is covered by the API tests
// (blog/tests/test_home_and_nav.py), so parallel E2E never races on shared state.
test("desktop: the header lists Blog right after the Learn group", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("/");
  // 026b: Courses and Answers sit in Learn; Blog stays a plain link until Scriptures joins it in Read
  const nav = page.getByRole("banner").getByRole("navigation", { name: en.nav.primaryLabel });
  const learnThenBlog = nav.locator("li:has(> button) + li > a");
  await expect(learnThenBlog).toHaveText("Blog");
  await expect(page.getByRole("banner").getByRole("link", { name: "Blog", exact: true })).toHaveAttribute(
    "href",
    "/blog",
  );
});

test("phone: Blog is a Menu item, not a tab", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await ready(page, "/hi");
  const tabBar = page.getByRole("navigation", { name: hi.nav.tabBarLabel });
  await expect(tabBar.getByRole("link", { name: "ब्लॉग", exact: true })).toHaveCount(0);
  await tabBar.getByRole("button", { name: hi.common.menu }).click();
  const menu = page.getByRole("dialog", { name: hi.common.menu });
  await expect(menu.getByRole("link", { name: "ब्लॉग", exact: true })).toHaveAttribute("href", "/hi/blog");
});

test("home: From the blog shows three article cards", async ({ page }) => {
  await page.goto("/");
  const row = page.getByRole("region", { name: "From the blog" });
  await expect(row.getByTestId("article-card")).toHaveCount(3);
  await expect(row.getByRole("link", { name: "More articles" })).toHaveAttribute("href", "/blog");
  await row.getByTestId("article-card").first().getByRole("link").first().click();
  await expect(page).toHaveURL(/\/blog\/[a-z0-9-]+$/);
});
