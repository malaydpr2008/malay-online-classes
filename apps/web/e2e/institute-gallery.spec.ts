// Slice 017 US3: the gallery on /institute and /institute/gallery — tabs, the program filter (CSS only), films
// that load only when played. Needs the CI stack's gallery sample (`seed_cms --gallery-sample`: 4 photos, 6 pieces
// of student work in "art" and "animation", 1 YouTube film with its own poster).
import { expect, test, type Page } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

const t = en.blocks.instituteGallery;

function gallery(page: Page) {
  return page.locator('[data-block="institute_gallery"]');
}

async function gotoReady(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

test("/institute: three tabs, keyboard operable, and a link to the full gallery", async ({ page }) => {
  await gotoReady(page, "/institute");
  const block = gallery(page);
  const tabs = block.getByRole("tab");
  await expect(tabs).toHaveText([t.photos, t.work, t.films]);
  await expect(tabs.first()).toHaveAttribute("aria-selected", "true");
  await tabs.first().focus();
  await page.keyboard.press("ArrowRight");
  await expect(tabs.nth(1)).toHaveAttribute("aria-selected", "true");
  await expect(block.getByRole("tabpanel")).toContainText(t.filter);
  await expect(block.getByRole("link", { name: t.fullGallery })).toHaveAttribute("href", "/institute/gallery");
});

test("student work: the program filter shows one program at a time, All restores", async ({ page }) => {
  await gotoReady(page, "/institute");
  const block = gallery(page);
  await block.getByRole("tab", { name: t.work }).click();
  const filter = block.getByRole("group", { name: t.filter });
  const items = block.locator("[data-gallery-filter] li[data-program]");
  await expect(items).toHaveCount(6);
  await filter.getByRole("radio", { name: /Basic animation \(3\)/ }).check();
  await expect(items.filter({ visible: true })).toHaveCount(3);
  for (const program of await items.filter({ visible: true }).evaluateAll((els) => els.map((el) => el.dataset.program)))
    expect(program).toBe("animation");
  await filter.getByRole("radio", { name: new RegExp(`^${t.all}`) }).check();
  await expect(items.filter({ visible: true })).toHaveCount(6);
});

test("films: nothing from YouTube loads before play; play swaps in the privacy-enhanced player", async ({ page }) => {
  const youtube: string[] = [];
  page.on("request", (request) => {
    if (/youtube|ytimg|googlevideo/.test(new URL(request.url()).hostname)) youtube.push(request.url());
  });
  await gotoReady(page, "/institute");
  const block = gallery(page);
  await block.getByRole("tab", { name: t.films }).click();
  const play = block.locator("a[data-enhance='video']");
  await expect(play).toBeVisible();
  await page.waitForLoadState("networkidle");
  expect(youtube).toEqual([]);
  await play.click();
  await expect(block.locator("iframe[src*='youtube-nocookie.com/embed/']")).toHaveCount(1);
});

test("/institute/gallery shows every item; Hindi falls back to the English collections", async ({ page }) => {
  await gotoReady(page, "/institute/gallery");
  const block = gallery(page);
  await expect(block.locator("li[data-program]")).toHaveCount(6);
  await expect(block.getByRole("link", { name: t.fullGallery })).toHaveCount(0);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Gallery");

  await gotoReady(page, "/hi/institute/gallery");
  await expect(gallery(page).getByRole("tab")).toHaveText([
    hi.blocks.instituteGallery.photos,
    hi.blocks.instituteGallery.work,
    hi.blocks.instituteGallery.films,
  ]);
});

test("without JavaScript the panels stack and the radios still filter", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("/institute");
  const block = gallery(page);
  await expect(block.locator("[data-tab-title]")).toHaveText([t.photos, t.work, t.films]);
  const items = block.locator("[data-gallery-filter] li[data-program]");
  await block.getByRole("radio", { name: /Sketching/ }).check();
  await expect(items.filter({ visible: true })).toHaveCount(3);
  await context.close();
});
