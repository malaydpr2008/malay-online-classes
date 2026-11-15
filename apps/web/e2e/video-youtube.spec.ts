// A YouTube-provider lesson plays in YouTube's own player, with nothing over it (ADR-0012). The
// IFrame API is replaced by a stub (deterministic, no network to YouTube in CI); a real-YouTube smoke
// runs only with E2E_REAL_YOUTUBE=1. Nothing may be requested from YouTube before a press (FR-021).
import { expect, type Page, test } from "./helpers/test";
import { slow } from "./helpers/gate";

const LESSON = "/courses/shapes-on-video/big-buck-bunny";
const TITLE = "An open movie on YouTube";

// A tiny stand-in for the YouTube IFrame Player API: a clock instead of a video.
const STUB = `
window.__yt = {};
window.YT = {
  PlayerState: { ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 },
  Player: function (element, options) {
    var state = { t: options.playerVars.start || 0, rate: 1, playing: false };
    var timer = 0;
    element.setAttribute("data-yt-stub", options.videoId);
    window.__yt.player = state;
    window.__yt.options = options;
    var emit = function (data) { options.events.onStateChange({ data: data }); };
    var api = {
      playVideo: function () { state.playing = true; clearInterval(timer);
        timer = setInterval(function () { state.t += 0.25 * state.rate; }, 250); emit(1); },
      seekTo: function (t) { state.t = t; },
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

test("YouTube's own player shows, with nothing of ours over it, and markers still seek it", async ({ page }) => {
  await stubYouTube(page);
  await page.goto(LESSON);
  await page.getByRole("button", { name: `Play video: ${TITLE}` }).click();
  const player = page.getByRole("region", { name: `Video player: ${TITLE}` });
  await expect(player).toHaveAttribute("data-state", "playing");
  const options = await page.evaluate(
    () =>
      (window as unknown as { __yt: { options: { host: string; playerVars: Record<string, unknown> } } }).__yt.options,
  );
  expect(options.host).toBe("https://www.youtube-nocookie.com");
  expect(options.playerVars.controls).toBe(1);

  // ADR-0012: YouTube's rules don't allow elements in front of its player
  await expect(player.getByRole("button")).toHaveCount(0);
  await expect(player.getByRole("slider")).toHaveCount(0);
  await expect(player.locator("> *")).toHaveCount(1); // only the element YouTube fills

  await page
    .getByTestId("marker-list")
    .filter({ visible: true })
    .first()
    .getByRole("button", { name: "0:12 Summary" })
    .click();
  await expect.poll(async () => Number((await stub(page)).t)).toBeGreaterThanOrEqual(12);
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
  await expect(page.locator(".video-player")).toHaveAttribute("data-state", /playing|paused/, {
    timeout: slow(30_000),
  });
});
