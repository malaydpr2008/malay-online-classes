// Slice 004 acceptance 3 (SC-003, US3): a YouTube-provider lesson plays in the same player. The
// IFrame API is replaced by a stub (deterministic, no network to YouTube in CI); a real-YouTube smoke
// runs only with E2E_REAL_YOUTUBE=1. Nothing may be requested from YouTube before a press (FR-021).
import { expect, type Page, test } from "@playwright/test";

const LESSON = "/courses/shapes-on-video/big-buck-bunny";
const TITLE = "An open movie on YouTube";

// A tiny stand-in for the YouTube IFrame Player API: a clock instead of a video.
const STUB = `
window.__yt = {};
window.YT = {
  PlayerState: { ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 },
  Player: function (element, options) {
    var state = { t: options.playerVars.start || 0, rate: 1, playing: false, volume: 100, muted: false };
    var timer = 0;
    element.setAttribute("data-yt-stub", options.videoId);
    window.__yt.player = state;
    window.__yt.options = options;
    var emit = function (data) { options.events.onStateChange({ data: data }); };
    var api = {
      playVideo: function () { state.playing = true; clearInterval(timer);
        timer = setInterval(function () { state.t += 0.25 * state.rate; }, 250); emit(1); },
      pauseVideo: function () { state.playing = false; clearInterval(timer); emit(2); },
      seekTo: function (t) { state.t = t; },
      setPlaybackRate: function (r) { state.rate = r; },
      setVolume: function (v) { state.volume = v; },
      mute: function () { state.muted = true; },
      unMute: function () { state.muted = false; },
      getCurrentTime: function () { return state.t; },
      getDuration: function () { return 634; },
      destroy: function () { clearInterval(timer); },
    };
    setTimeout(function () {
      if (window.__ytFail) { options.events.onError({ data: 150 }); return; }
      options.events.onReady();
      if (options.playerVars.autoplay) api.playVideo();
    }, 50);
    return api;
  },
};
if (window.onYouTubeIframeAPIReady) window.onYouTubeIframeAPIReady();
`;

async function stubYouTube(page: Page): Promise<string[]> {
  const youtubeRequests: string[] = [];
  page.on("request", (request) => {
    if (/youtube|ytimg|googlevideo/.test(new URL(request.url()).hostname)) youtubeRequests.push(request.url());
  });
  await page.route("https://www.youtube.com/iframe_api", (route) =>
    route.fulfill({ contentType: "text/javascript", body: STUB }),
  );
  return youtubeRequests;
}

const stub = (page: Page) =>
  page.evaluate(() => (window as unknown as { __yt: { player: Record<string, number | boolean> } }).__yt.player);

test("nothing comes from YouTube until play is pressed", async ({ page }) => {
  const youtubeRequests = await stubYouTube(page);
  await page.goto(LESSON);
  await page.waitForLoadState("networkidle");
  expect(youtubeRequests).toEqual([]);
  await page.getByRole("button", { name: `Play video: ${TITLE}` }).click();
  await expect.poll(() => youtubeRequests.length).toBeGreaterThan(0);
  expect(youtubeRequests[0]).toBe("https://www.youtube.com/iframe_api");
});

test("our controls drive the YouTube player", async ({ page, isMobile }) => {
  await stubYouTube(page);
  await page.goto(LESSON);
  await page.getByRole("button", { name: `Play video: ${TITLE}` }).click();
  const player = page.getByRole("region", { name: `Video player: ${TITLE}` });
  await expect(player).toHaveAttribute("data-state", "playing");
  expect(
    await page.evaluate(() => (window as unknown as { __yt: { options: { host: string } } }).__yt.options.host),
  ).toBe("https://www.youtube-nocookie.com");

  // YouTube cannot do these: hidden, not broken (US3-3)
  await expect(player.getByRole("button", { name: /^Quality/ })).toHaveCount(0);
  await expect(player.getByRole("button", { name: "Picture in picture" })).toHaveCount(0);

  await player.getByRole("button", { name: /^Speed/ }).click();
  await player.getByRole("menuitemradio", { name: "1.5×" }).click();
  expect((await stub(page)).rate).toBe(1.5);

  await page
    .getByTestId("marker-list")
    .filter({ visible: true })
    .first()
    .getByRole("button", { name: "0:12 Summary" })
    .click();
  await expect.poll(async () => Number((await stub(page)).t)).toBeGreaterThanOrEqual(12);

  if (!isMobile) {
    await player.focus();
    await page.keyboard.press("k");
    await expect(player).toHaveAttribute("data-state", "paused");
    expect((await stub(page)).playing).toBe(false);
    await page.keyboard.press("m");
    expect((await stub(page)).muted).toBe(true);
  }
});

test("a removed or private YouTube video shows a friendly message (US3-5)", async ({ page }) => {
  await stubYouTube(page);
  await page.addInitScript(() => {
    (window as unknown as { __ytFail: boolean }).__ytFail = true;
  });
  await page.goto(LESSON);
  await page.getByRole("button", { name: `Play video: ${TITLE}` }).click();
  await expect(page.locator(".video-player").getByRole("alert")).toHaveText("This video is not available right now.");
});

test("real YouTube smoke (advisory)", async ({ page }) => {
  test.skip(!process.env.E2E_REAL_YOUTUBE, "set E2E_REAL_YOUTUBE=1 to play the real video");
  await page.goto(LESSON);
  await page.getByRole("button", { name: `Play video: ${TITLE}` }).click();
  await expect(page.locator(".video-player")).toHaveAttribute("data-state", /playing|paused/, { timeout: 30_000 });
});
