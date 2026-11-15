import { type Browser, expect, type Page } from "@playwright/test";
import { slow } from "./gate";
import en from "../../messages/en.json" with { type: "json" };
import { PASSWORD, ready } from "./account";

export const YOUTUBE_LESSON = "/courses/shapes-on-video/big-buck-bunny";
export const YOUTUBE_TITLE = "An open movie on YouTube";
export const ARTICLE = "/courses/algebra-basics/what-is-a-variable";
export const YOUTUBE_DURATION = 634;

/**
 * Switches the theme for an axe check. Links fade between themes over 150 ms, so this waits for the colours
 * they settle on: a frame on the way there gave false contrast failures (#acb3c1 on #586175, neither a token).
 */
export async function settleOnTheme(page: Page, theme: string) {
  await page.evaluate(async (value) => {
    document.documentElement.classList.remove("light", "dark");
    document.documentElement.classList.add(value);
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    await Promise.allSettled(
      document
        .getAnimations()
        .filter((animation) => animation instanceof CSSTransition)
        .map((animation) => animation.finished),
    );
  }, theme);
}

/** The YouTube IFrame API as a clock (no network to YouTube; see video-youtube.spec.ts). */
const STUB = `
window.__yt = {};
window.YT = {
  PlayerState: { ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 },
  Player: function (element, options) {
    var state = { t: options.playerVars.start || 0 };
    window.__yt.player = state;
    window.__yt.start = options.playerVars.start || 0;
    var emit = function (data) { options.events.onStateChange({ data: data }); };
    // what a viewer's press on YouTube's own controls does
    window.__yt.pause = function () { emit(2); };
    var api = {
      playVideo: function () { emit(1); },
      seekTo: function (t) { state.t = t; },
      getCurrentTime: function () { return state.t; },
      getDuration: function () { return ${YOUTUBE_DURATION}; },
      destroy: function () {},
    };
    setTimeout(function () { options.events.onReady(); if (options.playerVars.autoplay) api.playVideo(); }, 50);
    return api;
  },
};
window.onYouTubeIframeAPIReady && window.onYouTubeIframeAPIReady();
`;

export async function stubYouTube(page: Page) {
  await page.route(/youtube(-nocookie)?\.com|ytimg\.com/, (route) => route.fulfill({ status: 200, body: "" }));
  await page.addInitScript(STUB);
}

/** A second device: a separate browser context, signed in through the real form. */
export async function secondDevice(browser: Browser, email: string, viewport?: { width: number; height: number }) {
  const context = await browser.newContext(viewport ? { viewport } : {});
  const page = await context.newPage();
  await ready(page, "/auth/login");
  await page.getByLabel(en.auth.login.email).fill(email);
  await page.getByLabel(en.auth.login.password, { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: en.auth.login.submit }).click();
  await expect(page.getByRole("button", { name: en.common.accountMenu })).toBeVisible({ timeout: slow(15_000) });
  return { context, page };
}

const isReport = (url: string, method: string) =>
  method === "PUT" && /\/api\/v1\/me\/progress\/lessons\/[^/]+\/$/.test(url);

export function waitForReport(page: Page) {
  return page.waitForResponse((response) => isReport(response.url(), response.request().method()));
}

export async function pressPlay(page: Page, title = YOUTUBE_TITLE) {
  await page.getByRole("button", { name: new RegExp(`^(Play video: ${title}|Play from )`) }).click();
  const player = page.getByRole("region", { name: `Video player: ${title}` });
  await expect(player).toHaveAttribute("data-state", /playing/, { timeout: slow(20_000) });
  return player;
}

/** A viewer pausing with YouTube's own controls (the stub's stand-in for them). */
export async function pauseOnYouTube(page: Page) {
  await page.evaluate(() => (window as unknown as { __yt: { pause(): void } }).__yt.pause());
}

/** Moves the stub's clock, lets the player see it, then pauses: the pause is what sends the report. */
export async function playTo(page: Page, seconds: number) {
  await page.evaluate((t) => {
    (window as unknown as { __yt: { player: { t: number } } }).__yt.player.t = t;
  }, seconds);
  await page.waitForTimeout(600);
  const saved = waitForReport(page);
  await pauseOnYouTube(page);
  return saved;
}

/** The row of the lesson being read (on phones the curriculum is in a tab, so it may not be displayed). */
export function currentRow(page: Page) {
  return page.locator("li[data-lesson-key]:has(a[aria-current='page'])").first();
}
