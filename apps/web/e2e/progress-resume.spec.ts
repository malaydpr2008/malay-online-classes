// Slice 005 acceptance 1 (US1, SC-001, SC-005): a Learner resumes on another device. Separate browser
// contexts stand in for devices. YouTube's API is a stub, so this runs in every browser; the
// self-hosted path is in video-player.spec.ts (it needs H.264).
import { expect, test } from "@playwright/test";
import { ready, signUpAndVerify } from "./helpers/account";
import {
  ARTICLE,
  currentRow,
  pressPlay,
  playTo,
  secondDevice,
  stubYouTube,
  waitForReport,
  YOUTUBE_DURATION,
  YOUTUBE_LESSON,
} from "./helpers/progress";

test("a video resumes on another device, with Start over and ?t= winning", async ({ page, browser }) => {
  await stubYouTube(page);
  const email = await signUpAndVerify(page, "resume");
  await ready(page, YOUTUBE_LESSON);
  await pressPlay(page);
  expect((await (await playTo(page, 120)).json()).position).toBe(120);

  const { context, page: phone } = await secondDevice(browser, email);
  await stubYouTube(phone);
  await ready(phone, YOUTUBE_LESSON);
  await expect(phone.getByTestId("resume-notice")).toContainText("Resuming from 2:00");
  await pressPlay(phone);
  await expect.poll(() => phone.evaluate(() => (window as never as { __yt: { start: number } }).__yt.start)).toBe(120);

  // Start over goes back to the beginning, without forgetting anything else
  await ready(phone, YOUTUBE_LESSON);
  await phone.getByRole("button", { name: "Start over" }).click();
  await expect(phone.getByTestId("resume-notice")).not.toContainText("Resuming");
  await pressPlay(phone);
  await expect.poll(() => phone.evaluate(() => (window as never as { __yt: { start: number } }).__yt.start)).toBe(0);

  // a link's own time wins, and there is nothing to announce
  await ready(phone, `${YOUTUBE_LESSON}?t=30`);
  await expect(phone.getByRole("button", { name: /Play from 0:30/ })).toBeVisible();
  await expect(phone.getByTestId("resume-notice")).not.toContainText("Resuming");
  await context.close();
});

test("a completed video starts from the beginning and the course offers the next step", async ({ page, browser }) => {
  await stubYouTube(page);
  const email = await signUpAndVerify(page, "restart");
  await ready(page, "/courses/shapes-on-video");
  await expect(page.getByRole("link", { name: "Start learning" })).toBeVisible();
  await ready(page, YOUTUBE_LESSON);
  await pressPlay(page);
  await playTo(page, Math.ceil(YOUTUBE_DURATION * 0.95));

  const { context, page: phone } = await secondDevice(browser, email);
  await stubYouTube(phone);
  await ready(phone, YOUTUBE_LESSON);
  await expect(phone.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  await expect(phone.getByTestId("resume-notice")).not.toContainText("Resuming");
  await ready(phone, "/courses/shapes-on-video");
  await expect(phone.getByRole("link", { name: /^Resume / })).toBeVisible();
  await context.close();
});

test("an article continues from its reading depth on another device", async ({ page, browser }) => {
  const email = await signUpAndVerify(page, "reader");
  await ready(page, ARTICLE);
  const key = await currentRow(page).getAttribute("data-lesson-key");
  // the seeded articles are short, so the depth is set directly; scrolling is covered in progress-complete
  await ready(page, "/courses");
  const status = await page.evaluate(async (lesson) => {
    const csrf = document.cookie.match(/csrftoken=([^;]*)/)?.[1] ?? "";
    const response = await fetch(`/api/v1/me/progress/lessons/${lesson}/`, {
      method: "PUT",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({ position: 50, percent: 50 }),
    });
    return response.status;
  }, key);
  expect(status).toBe(200);

  const { context, page: phone } = await secondDevice(browser, email, { width: 360, height: 300 });
  await ready(phone, ARTICLE);
  await phone.getByRole("button", { name: "Continue reading" }).click();
  await expect.poll(() => phone.evaluate(() => window.scrollY)).toBeGreaterThan(0);
  await expect(phone.getByRole("button", { name: "Continue reading" })).toHaveCount(0);
  await context.close();
});

test("playback sends at most one report per 15 seconds", async ({ page, browserName, isMobile }) => {
  test.skip(browserName !== "chromium" || isMobile, "one browser is enough for a timing check");
  await stubYouTube(page);
  await signUpAndVerify(page, "rate");
  const reports: string[] = [];
  page.on("request", (request) => {
    if (request.method() === "PUT" && request.url().includes("/me/progress/lessons/")) reports.push(request.url());
  });
  await ready(page, YOUTUBE_LESSON);
  const first = waitForReport(page);
  await pressPlay(page);
  await first;
  await page.evaluate(() => {
    const clock = (window as never as { __yt: { player: { t: number } } }).__yt.player;
    window.setInterval(() => (clock.t += 1), 1000);
  });
  await page.waitForTimeout(17_000);
  expect(reports.length).toBeLessThanOrEqual(2); // the first play, and one tick
});

test("a Visitor sends no progress to the server", async ({ page }) => {
  await stubYouTube(page);
  const calls: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/me/progress/")) calls.push(request.url());
  });
  await ready(page, YOUTUBE_LESSON);
  await pressPlay(page);
  await page.waitForTimeout(500);
  await page
    .getByRole("region", { name: /Video player/ })
    .getByRole("button", { name: "Pause" })
    .first()
    .click();
  await page.waitForTimeout(500);
  expect(calls).toEqual([]);
});

test("trailers and embeds report nothing, even for a Learner", async ({ page, request, browserName, isMobile }) => {
  test.skip(browserName !== "chromium" || isMobile, "one browser is enough: the tracker isn't on these pages");
  await signUpAndVerify(page, "embed");
  const calls: string[] = [];
  page.on("request", (call) => {
    if (call.method() === "PUT" && call.url().includes("/me/progress/")) calls.push(call.url());
  });
  const course = await (await request.get("/api/v1/courses/shapes-on-video/")).json();
  const playing = { state: "playing", time: 5, duration: 20 };
  for (const path of [course.trailer.embed_url, "/courses/shapes-on-video"]) {
    await page.goto(path);
    await page.evaluate((detail) => {
      window.dispatchEvent(new CustomEvent("moc:video-state", { detail }));
      window.dispatchEvent(new CustomEvent("moc:video-state", { detail: { ...detail, state: "paused" } }));
      window.dispatchEvent(new Event("pagehide"));
    }, playing);
    await page.waitForTimeout(300);
  }
  expect(calls).toEqual([]);
});
