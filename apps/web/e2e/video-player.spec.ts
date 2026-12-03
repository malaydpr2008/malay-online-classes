// Slice 004 acceptance 2, automated half (SC-002, SC-007, US2): the seeded self-hosted lesson plays
// with every control, by mouse and keyboard, in English and Hindi. Real Android Chrome and iPhone
// Safari are checked by hand (quickstart § 4). Playwright's bundled Chromium has no H.264/AAC, so
// Chromium runs as Google Chrome; a WebKit build without H.264 skips playback (research R16).
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "./helpers/test";
import { slow } from "./helpers/gate";
import { ready, signUpAndVerify } from "./helpers/account";
import { secondDevice } from "./helpers/progress";

const LESSON = "/courses/shapes-on-video/shapes-video";
const TITLE = "Shapes in 20 seconds";

/** HLS with H.264/AAC: Media Source (hls.js) or native HLS (Safari). Playwright's Windows WebKit has neither. */
async function canPlayH264(page: Page): Promise<boolean> {
  return page.evaluate(() => {
    const type = 'video/mp4; codecs="avc1.640028,mp4a.40.2"';
    const mse =
      window.MediaSource ?? (window as unknown as { ManagedMediaSource?: typeof MediaSource }).ManagedMediaSource;
    return (
      Boolean(mse?.isTypeSupported(type)) ||
      document.createElement("video").canPlayType("application/vnd.apple.mpegurl") !== ""
    );
  });
}

async function startPlayer(page: Page, path = LESSON) {
  await page.goto(path);
  test.skip(!(await canPlayH264(page)), "this browser build cannot decode H.264 (checked on real devices)");
  await page.getByRole("button", { name: `Play video: ${TITLE}` }).click();
  const player = page.getByRole("region", { name: `Video player: ${TITLE}` });
  await expect(player).toHaveAttribute("data-state", /playing|paused/, { timeout: slow(20_000) });
  if ((await player.getAttribute("data-state")) === "paused") {
    // the browser refused autoplay: the big play button asks for one more press
    await player.getByRole("button", { name: "Play", exact: true }).first().click();
  }
  await expect(player).toHaveAttribute("data-state", "playing", { timeout: slow(20_000) });
  return player;
}

const video = (page: Page) => page.locator(".video-player video");
const currentTime = (page: Page) => video(page).evaluate((element: HTMLVideoElement) => element.currentTime);

test("plays with speed, quality and captions menus", async ({ page }) => {
  const player = await startPlayer(page);
  await player.getByRole("button", { name: /^Speed/ }).click();
  await player.getByRole("menuitemradio", { name: "1.5×" }).click();
  expect(await video(page).evaluate((element: HTMLVideoElement) => element.playbackRate)).toBe(1.5);

  await player.getByRole("button", { name: /^Quality/ }).click();
  const qualities = player.getByRole("menuitemradio");
  await expect(qualities).toHaveText(
    ["✓Auto", "720p", "480p", "360p"].map((text) => new RegExp(text.replace("✓", ""))),
  );
  await player.getByRole("menuitemradio", { name: "480p" }).click();

  await player.getByRole("button", { name: /^Captions/ }).click();
  await player.getByRole("menuitemradio", { name: "Hindi" }).click();
  const showing = await video(page).evaluate((element: HTMLVideoElement) =>
    Array.from(element.textTracks)
      .filter((track) => track.mode === "showing")
      .map((track) => track.language),
  );
  expect(showing).toEqual(["hi"]);
});

test("chapter markers and transcript lines seek the video", async ({ page, isMobile }) => {
  await startPlayer(page);
  const markers = page.getByTestId("marker-list").filter({ visible: true }).first();
  await markers.getByRole("button", { name: "0:12 Summary" }).click();
  await expect.poll(() => currentTime(page)).toBeGreaterThanOrEqual(11.5);
  await expect(markers.getByRole("button", { name: "0:12 Summary" })).toHaveAttribute("aria-current", "true");

  if (isMobile) await page.getByRole("tab", { name: "Transcript" }).click();
  await page
    .getByTestId("transcript")
    .getByRole("button", { name: /^0:05 / })
    .click();
  await expect.poll(() => currentTime(page)).toBeLessThan(9);
  await expect.poll(() => currentTime(page)).toBeGreaterThanOrEqual(4.5);
});

test("a marker press before playing starts the player at that time", async ({ page }) => {
  await page.goto(LESSON);
  test.skip(!(await canPlayH264(page)), "no H.264 in this browser build");
  await page
    .getByTestId("marker-list")
    .filter({ visible: true })
    .first()
    .getByRole("button", { name: "0:05 Squares" })
    .click();
  await expect.poll(() => currentTime(page), { timeout: slow(20_000) }).toBeGreaterThanOrEqual(4.5);
});

test("?t= positions the video; play still needs a press", async ({ page }) => {
  await page.goto(`${LESSON}?t=0m7s`);
  test.skip(!(await canPlayH264(page)), "no H.264 in this browser build");
  await page.getByRole("button", { name: "Play from 0:07" }).click();
  const player = page.locator(".video-player");
  await expect(player).toHaveAttribute("data-state", /playing|paused/, { timeout: slow(20_000) });
  await expect.poll(() => currentTime(page), { timeout: slow(20_000) }).toBeGreaterThanOrEqual(6.5);
});

test("every shortcut works by keyboard alone (SC-007)", async ({ page, isMobile }) => {
  test.skip(isMobile, "keyboard shortcuts are a desktop feature");
  const player = await startPlayer(page);
  await player.focus();
  await page.keyboard.press("k");
  await expect(player).toHaveAttribute("data-state", "paused");
  const before = await currentTime(page);
  await page.keyboard.press("l");
  await expect.poll(() => currentTime(page)).toBeGreaterThanOrEqual(Math.min(before + 9.5, 19));
  await page.keyboard.press("j");
  await expect.poll(() => currentTime(page)).toBeLessThanOrEqual(before + 0.5);
  await page.keyboard.press("5");
  await expect.poll(() => currentTime(page)).toBeGreaterThanOrEqual(9);
  await page.keyboard.press("m");
  expect(await video(page).evaluate((element: HTMLVideoElement) => element.muted)).toBe(true);
  await page.keyboard.press(">");
  expect(await video(page).evaluate((element: HTMLVideoElement) => element.playbackRate)).toBe(1.25);
  await page.keyboard.press("c");
  await expect(player.getByRole("button", { name: /^Captions: English/ })).toBeVisible();
  await page.keyboard.press("?");
  await expect(player.getByRole("dialog", { name: "Keyboard shortcuts" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(player.getByRole("dialog")).toHaveCount(0);
  await page.keyboard.press(" ");
  await expect(player).toHaveAttribute("data-state", "playing");

  // every control is reachable with Tab and has a name
  const names: string[] = [];
  for (let i = 0; i < 16; i += 1) {
    await page.keyboard.press("Tab");
    const name = await page.evaluate(() => {
      const element = document.activeElement as HTMLElement | null;
      return element?.closest(".video-player") ? (element.getAttribute("aria-label") ?? element.textContent ?? "") : "";
    });
    if (name) names.push(name);
  }
  for (const control of ["Pause", "Back 10 seconds", "Forward 10 seconds", "Seek", "Full screen"]) {
    expect(names, control).toContain(control);
  }
});

test("speed and captions are remembered on the device", async ({ page }) => {
  const player = await startPlayer(page);
  await player.getByRole("button", { name: /^Speed/ }).click();
  await player.getByRole("menuitemradio", { name: "1.25×" }).click();
  await player.getByRole("button", { name: /^Captions/ }).click();
  await player.getByRole("menuitemradio", { name: "English" }).click();
  await page.reload();
  const again = await startPlayer(page);
  await expect(again.getByRole("button", { name: "Speed: 1.25×" })).toBeVisible();
  await expect(again.getByRole("button", { name: "Captions: English" })).toBeVisible();
});

test("the Hindi page speaks Hindi", async ({ page }) => {
  await page.goto(`/hi${LESSON}`);
  await expect(page.getByRole("button", { name: "वीडियो चलाएँ: 20 सेकंड में आकृतियाँ" })).toBeVisible();
  await expect(page.getByTestId("marker-list").filter({ visible: true }).first()).toContainText("सारांश");
});

test("on phones the player stays at the top while scrolling", async ({ page, isMobile }) => {
  test.skip(!isMobile, "mobile layout");
  await page.goto(LESSON);
  await page.evaluate(() => window.scrollBy(0, 600));
  await expect.poll(async () => (await page.getByTestId("video-stage").boundingBox())?.y ?? 99).toBeLessThan(2);
});

test("video lesson has no serious accessibility violations", async ({ page }) => {
  for (const path of [LESSON, `/hi${LESSON}`]) {
    await page.goto(path);
    const results = await new AxeBuilder({ page }).analyze();
    const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(serious, `${path}: ${serious.map((v) => v.id).join(", ")}`).toEqual([]);
  }
  await page.goto(LESSON);
  if (await canPlayH264(page)) {
    await page.getByRole("button", { name: `Play video: ${TITLE}` }).click();
    const player = page.locator(".video-player");
    await expect(player).toHaveAttribute("data-state", /playing|paused/, {
      timeout: slow(20_000),
    });
    // Scan the started player's controls while paused: in WebKit a scan during playback sometimes never returned
    // (3 of 40 runs in home-cloud's dev VM, G5). Pausing with our own button also checks that control.
    if ((await player.getAttribute("data-state")) === "playing") {
      await player.getByRole("button", { name: "Pause", exact: true }).first().click();
      await expect(player).toHaveAttribute("data-state", "paused");
    }
    const results = await new AxeBuilder({ page }).include(".video-player").analyze();
    const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(serious, serious.map((v) => v.id).join(", ")).toEqual([]);
  }
});

test("a self-hosted video resumes on another device (005 SC-001)", async ({ page, browser }) => {
  const email = await signUpAndVerify(page, "hls-resume");
  const player = await startPlayer(page);
  await video(page).evaluate((element: HTMLVideoElement) => {
    element.currentTime = 10;
  });
  await expect.poll(() => currentTime(page)).toBeGreaterThanOrEqual(10);
  const saved = page.waitForResponse((response) => response.url().includes("/me/progress/lessons/") && response.ok());
  await player.getByRole("button", { name: "Pause" }).first().click();
  expect((await (await saved).json()).position).toBeGreaterThanOrEqual(9);

  const { context, page: phone } = await secondDevice(browser, email);
  await ready(phone, LESSON);
  await expect(phone.getByTestId("resume-notice")).toContainText(/Resuming from 0:1\d/);
  await expect(phone.getByRole("button", { name: /^Play from 0:1\d/ })).toBeVisible();
  await context.close();
});
