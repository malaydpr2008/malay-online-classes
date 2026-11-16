// Slice 004 US5 (FR-025, FR-026): library videos embed with no client code on the host page — the
// shell script swaps the poster link for the embed page in an iframe. Seeded by `seed_videos`:
// a Video embed block in the YouTube lesson's notes, and the clip as the course trailer.
import { expect, type FrameLocator, type Page, test } from "./helpers/test";
import { slow } from "./helpers/gate";

const LESSON = "/courses/shapes-on-video/big-buck-bunny";
const COURSE = "/courses/shapes-on-video";

async function canPlayHls(page: Page) {
  return page.evaluate(() => {
    const mse =
      window.MediaSource ?? (window as unknown as { ManagedMediaSource?: typeof MediaSource }).ManagedMediaSource;
    return (
      Boolean(mse?.isTypeSupported('video/mp4; codecs="avc1.640028,mp4a.40.2"')) ||
      document.createElement("video").canPlayType("application/vnd.apple.mpegurl") !== ""
    );
  });
}

async function expectPlaying(frame: FrameLocator) {
  const player = frame.locator(".video-player");
  await expect(player).toHaveAttribute("data-state", /playing|paused/, { timeout: slow(20_000) });
  if ((await player.getAttribute("data-state")) === "paused") {
    await player.getByRole("button", { name: "Play", exact: true }).first().click();
  }
  await expect(player).toHaveAttribute("data-state", "playing", { timeout: slow(20_000) });
}

test("a Video embed block plays the library video in a frame", async ({ page }) => {
  await page.goto(LESSON);
  const link = page.getByRole("link", { name: "Play video: The shapes clip, embedded" });
  await expect(link).toHaveAttribute("href", /^\/embed\/video\/[\w-]+\?locale=en$/);
  test.skip(!(await canPlayHls(page)), "this browser build cannot play HLS (checked on real devices)");
  await link.click();
  const iframe = page.locator('iframe[src*="/embed/video/"]');
  await expect(iframe).toHaveAttribute("title", "The shapes clip, embedded");
  await expectPlaying(page.frameLocator('iframe[src*="/embed/video/"]'));
});

test("the course trailer plays from the landing page", async ({ page }) => {
  await page.goto(COURSE);
  const trailer = page.getByRole("link", { name: "Watch trailer" });
  await expect(trailer).toBeVisible();
  test.skip(!(await canPlayHls(page)), "this browser build cannot play HLS (checked on real devices)");
  await trailer.click();
  await expectPlaying(page.frameLocator('iframe[src*="/embed/video/"]'));
});

test("the embed page may only be framed by our own pages", async ({ page }) => {
  await page.goto(COURSE);
  const href = await page.getByRole("link", { name: "Watch trailer" }).getAttribute("href");
  const response = await page.request.get(href!);
  expect(response.status()).toBe(200);
  // the production router adds the site policy (slice 014); framing stays limited to our own pages
  expect(response.headers()["content-security-policy"]).toContain("frame-ancestors 'self'");
  expect((await page.request.get("/embed/video/no-such-token")).status()).toBe(404);
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });

  test("the poster link opens the embed page", async ({ page }) => {
    await page.goto(LESSON);
    await page.getByRole("link", { name: "Play video: The shapes clip, embedded" }).click();
    await expect(page).toHaveURL(/\/embed\/video\//);
    await expect(page.getByTestId("video-stage")).toBeVisible();
  });
});
