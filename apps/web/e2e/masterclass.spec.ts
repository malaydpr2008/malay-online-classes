// Slice 004 US4 (FR-023): masterclasses live on their own page; old course and lesson URLs redirect
// there in both languages; the chapters rail seeks and follows playback. Seeded by `seed_videos`.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "./helpers/test";
import { slow } from "./helpers/gate";

const PAGE = "/masterclass/thinking-with-shapes";

test("course and lesson URLs redirect to the masterclass page, in English and Hindi", async ({ page }) => {
  for (const [from, to] of [
    ["/courses/thinking-with-shapes", PAGE],
    ["/courses/thinking-with-shapes/full-session", PAGE],
    ["/hi/courses/thinking-with-shapes", `/hi${PAGE}`],
  ]) {
    await page.goto(from!); // WebKit may hand back no final response after the redirect
    await expect(page).toHaveURL((url) => url.pathname === to);
    await expect(page.getByTestId("video-stage")).toBeVisible();
  }
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("आकृतियों से सोचना");
});

test("catalog cards link straight to the masterclass", async ({ page }) => {
  await page.goto("/courses?format=masterclass");
  const card = page.getByTestId("course-card").filter({ hasText: "Thinking with shapes" });
  await expect(card.getByRole("link").first()).toHaveAttribute("href", PAGE);
});

test("the page shows player, chapters, notes and transcript", async ({ page }) => {
  await page.goto(PAGE);
  await expect(page.getByRole("heading", { level: 1, name: "Thinking with shapes" })).toBeVisible();
  await expect(page.getByTestId("video-stage")).toBeVisible();
  const rail = page.getByRole("navigation", { name: "Chapters" });
  await expect(rail.getByRole("button")).toHaveText([/0:00\s*Introduction/, /0:05\s*Squares/, /0:12\s*Summary/]);
  await expect(page.getByRole("heading", { name: "Before you watch" })).toBeVisible();
  await expect(page.getByTestId("transcript")).toBeVisible();
});

test("a chapter press starts the video there and the rail follows", async ({ page }) => {
  await page.goto(PAGE);
  const playable = await page.evaluate(() => {
    const mse =
      window.MediaSource ?? (window as unknown as { ManagedMediaSource?: typeof MediaSource }).ManagedMediaSource;
    return (
      Boolean(mse?.isTypeSupported('video/mp4; codecs="avc1.640028,mp4a.40.2"')) ||
      document.createElement("video").canPlayType("application/vnd.apple.mpegurl") !== ""
    );
  });
  test.skip(!playable, "this browser build cannot play HLS (checked on real devices)");
  const summary = page.getByRole("navigation", { name: "Chapters" }).getByRole("button", { name: /0:12\s*Summary/ });
  await summary.click();
  const time = () => page.locator(".video-player video").evaluate((video: HTMLVideoElement) => video.currentTime);
  await expect.poll(time, { timeout: slow(20_000) }).toBeGreaterThanOrEqual(11.5);
  await expect(summary).toHaveAttribute("aria-current", "true");
});

test("masterclass page has no serious accessibility violations", async ({ page }) => {
  for (const path of [PAGE, `/hi${PAGE}`]) {
    await page.goto(path);
    const results = await new AxeBuilder({ page }).analyze();
    const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(serious, `${path}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
  }
});
