// Slice 004 acceptance 1 (SC-001, US1): a large upload survives a network drop and resumes after a
// reload; a broken file ends Failed with Retry. Runs against the compose.ci.yml stack (tusd, the
// video worker, VIDEO_CHUNK_BYTES = 1 MB so a 30 MB clip has 30 chunks). The 2 GB run is manual
// (quickstart § 2). Needs ffmpeg on the machine running Playwright (GitHub runners have it).
import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import { expect, type Page, type Request, test } from "@playwright/test";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "admin flows run once (desktop Chromium)");
test.describe.configure({ mode: "serial" });

// One Content Editor (with 2FA used in this session) for every test: new sign-ups are rate limited.
let editorState = "";
test.beforeAll(async ({ browser }, info) => {
  const context = await browser.newContext({ baseURL: info.project.use.baseURL });
  await staffWithTwoFactor(await context.newPage(), "Content Editor");
  editorState = info.outputPath("editor-state.json");
  await context.storageState({ path: editorState });
  await context.close();
});
test.use({ storageState: async ({}, provide) => provide(editorState) });

const UPLOAD_PAGE = "/cms-admin/snippets/videos/videoasset/add/";

function makeClip(path: string, seconds: number) {
  // noisy video does not compress: ~30 MB for 25 s at this bitrate
  execFileSync("ffmpeg", [
    "-v", "error", "-y",
    "-f", "lavfi", "-i", `testsrc2=size=1280x720:rate=25:duration=${seconds}`,
    "-f", "lavfi", "-i", `sine=duration=${seconds}`,
    "-vf", "noise=alls=40:allf=t", "-c:v", "libx264", "-preset", "ultrafast", "-b:v", "10M",
    "-c:a", "aac", "-shortest", path,
  ]); // prettier-ignore
}

/** Successful PATCH offsets (the bytes the server accepted), recorded from the page's network. */
function recordPatches(page: Page) {
  const accepted: number[] = [];
  page.on("requestfinished", async (request: Request) => {
    if (request.method() !== "PATCH" || !request.url().includes("/uploads/")) return;
    const response = await request.response();
    if (response?.status() === 204) accepted.push(Number(request.headers()["upload-offset"]));
  });
  return accepted;
}

/** Hold each chunk briefly, so the upload is still running when the test cuts or reloads it. */
async function slowChunks(page: Page) {
  await page.route("**/uploads/**", async (route) => {
    if (route.request().method() === "PATCH") await new Promise((resolve) => setTimeout(resolve, 300));
    await route.continue();
  });
}

async function progress(page: Page): Promise<number> {
  return Number(await page.locator('[data-testid="upload-progress"] progress').getAttribute("value"));
}

test("a 30 MB upload survives going offline and becomes a ready video", async ({ page, context }, info) => {
  test.setTimeout(300_000);
  const clip = info.outputPath("lecture-drop.mp4");
  makeClip(clip, 25);
  await page.goto(UPLOAD_PAGE);
  await slowChunks(page);
  const accepted = recordPatches(page);

  await page.getByTestId("video-file").setInputFiles(clip);
  await expect.poll(() => progress(page), { timeout: 60_000 }).toBeGreaterThanOrEqual(30);
  await context.setOffline(true);
  await expect(page.getByTestId("upload-status")).toContainText("Connection lost");
  // 20 s keeps CI fast; the full 60 s drop is the manual SC-001 run (validation.md)
  await page.waitForTimeout(20_000);
  const offlineAt = await progress(page);
  await context.setOffline(false);

  // completes and opens the new video, which is processed to Ready
  await expect(page).toHaveURL(/\/videoasset\/edit\/\d+\//, { timeout: 180_000 });
  expect(offlineAt).toBeLessThan(100);
  const offsets = [...accepted].sort((a, b) => a - b);
  expect(new Set(offsets).size).toBe(offsets.length); // no chunk was accepted twice
  expect(offsets[0]).toBe(0);
  await expect(page.getByTestId("video-status")).toContainText("Ready", { timeout: 120_000 });
  await expect(page.getByTestId("video-status")).toContainText("720p");
});

test("after a reload the same file resumes instead of starting over", async ({ page }, info) => {
  test.setTimeout(240_000);
  const clip = info.outputPath("lecture-reload.mp4");
  makeClip(clip, 25);
  await page.goto(UPLOAD_PAGE);
  await slowChunks(page);
  await page.getByTestId("video-file").setInputFiles(clip);
  await expect.poll(() => progress(page), { timeout: 60_000 }).toBeGreaterThanOrEqual(25);
  expect(await progress(page)).toBeLessThan(90); // still uploading when the page reloads

  await page.reload();
  const accepted = recordPatches(page);
  await page.getByTestId("video-file").setInputFiles(clip);
  await expect(page.getByTestId("upload-status")).toContainText(/Resuming|%/);
  await expect(page).toHaveURL(/\/videoasset\/edit\/\d+\//, { timeout: 180_000 });
  expect(Math.min(...accepted)).toBeGreaterThan(0); // the resumed upload never re-sent byte 0
});

test("a broken file ends Failed with a reason and a Retry button", async ({ page }, info) => {
  test.setTimeout(180_000);
  const broken = info.outputPath("broken.mp4");
  writeFileSync(broken, Buffer.alloc(4096, 7));
  await page.goto(UPLOAD_PAGE);
  await page.getByTestId("video-file").setInputFiles(broken);
  await expect(page).toHaveURL(/\/videoasset\/edit\/\d+\//, { timeout: 60_000 });
  const status = page.getByTestId("video-status");
  await expect(status).toContainText("Failed", { timeout: 120_000 });
  await expect(status.getByRole("button", { name: "Retry" })).toBeVisible();
});

test("files that are not videos are refused before uploading", async ({ page }, info) => {
  const pdf = info.outputPath("notes.pdf");
  writeFileSync(pdf, "%PDF-1.4 not a video");
  await page.goto(UPLOAD_PAGE);
  await page.getByTestId("video-file").setInputFiles(pdf);
  await expect(page.getByTestId("upload-error")).toContainText("Only MP4, MOV, MKV and WebM");
});
