// Slice 018b (research R6): the pictures of the admin's block picker. For every block type on /dev/blocks, the
// first example in the default theme (marked `data-shot`), light theme, desktop width, English, at half scale,
// as JPEG. Output: apps/api/cms/static/cms/block-previews/{type}.jpg (committed; served to the admin only).
import { mkdirSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, type Page, test } from "@playwright/test";

const OUT = fileURLToPath(new URL("../../../api/cms/static/cms/block-previews/", import.meta.url));
const MAX_HEIGHT = 1200; // CSS px: a tall block shows its top, which is what tells it apart
const MAX_BYTES = 80 * 1024;

/** Continue learning is empty for visitors: for its picture, the API answers as a Learner with two courses
 * in progress (sample data, this browser only). */
async function asLearner(page: Page) {
  await page.route("**/api/v1/me/session/", (route) =>
    route.fulfill({ json: { user: { full_name: "Asha Verma", email: "asha@example.com", can_admin: false } } }),
  );
  const cover = (from: string, to: string) =>
    "data:image/svg+xml," +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180"><defs><linearGradient id="g" x2="1" y2="1">` +
        `<stop offset="0" stop-color="${from}"/><stop offset="1" stop-color="${to}"/></linearGradient></defs>` +
        `<rect width="320" height="180" fill="url(#g)"/></svg>`,
    );
  const row = (title: string, percent: number, lesson: string, colours: [string, string]) => ({
    course: { title, path: "/courses/algebra-basics", cover: { src: cover(...colours) } },
    progress: { percent, resume: { title: lesson, path: "/courses/algebra-basics/what-is-a-variable" } },
  });
  await page.route("**/api/v1/me/learning/continue/**", (route) =>
    route.fulfill({
      json: [
        row("Algebra basics", 40, "What is a variable?", ["#1e2a4a", "#f59e0b"]),
        row("Python for beginners", 75, "Loops", ["#0f766e", "#1e2a4a"]),
      ],
    }),
  );
}

test("block shots", async ({ browser, baseURL }) => {
  mkdirSync(OUT, { recursive: true });
  const context = await browser.newContext({
    baseURL,
    viewport: { width: 1280, height: 900 },
    deviceScaleFactor: 0.5,
    reducedMotion: "reduce",
  });
  await context.addInitScript(() => localStorage.setItem("theme", "light"));
  const page = await context.newPage();
  await page.goto("/dev/blocks");
  await page.locator("html[data-hydrated]").waitFor({ state: "attached", timeout: 60_000 });

  const types = await page
    .locator("section[id^='gallery-']")
    .evaluateAll((sections) => sections.map((section) => section.id.replace(/^gallery-/, "")));
  const missing: string[] = [];
  const written: string[] = [];
  for (const type of types) {
    console.log(`block-shots: ${type}`);
    await page.unrouteAll();
    if (type === "continue_learning") await asLearner(page);
    await page.goto("/dev/blocks");
    await page.locator("html[data-hydrated]").waitFor({ state: "attached", timeout: 60_000 });
    // keep only this block's example: shooting inside the whole gallery (every block × theme) is very slow
    const found = await page.evaluate((name) => {
      const example = document.querySelector(`[data-shot="${name}"]`);
      if (!example) return false;
      const main = document.querySelector("main") ?? document.body;
      main.replaceChildren(example);
      return true;
    }, type);
    if (!found) {
      missing.push(type);
      continue;
    }
    const shot = page.locator(`[data-shot="${type}"]`);
    if (type === "continue_learning") {
      await shot.locator('[data-enhance="continue-learning"]:not([hidden])').waitFor({ timeout: 15_000 });
    }
    // pictures inside the block are lazy: wait until each has loaded or failed (at most 10 s)
    await shot.evaluate(async (element) => {
      const images = [...element.querySelectorAll("img")];
      images.forEach((image) => (image.loading = "eager"));
      const settled = (image: HTMLImageElement) =>
        new Promise((done) => {
          image.addEventListener("load", done, { once: true });
          image.addEventListener("error", done, { once: true });
        });
      const waits = images.filter((image) => !image.complete).map(settled);
      await Promise.race([Promise.all(waits), new Promise((done) => setTimeout(done, 10_000))]);
    });
    await page.waitForLoadState("networkidle", { timeout: 10_000 }).catch(() => null);
    const box = (await shot.boundingBox())!;
    await page.screenshot({
      path: join(OUT, `${type}.jpg`),
      type: "jpeg",
      quality: 70,
      fullPage: true,
      animations: "disabled",
      clip: { ...box, height: Math.max(1, Math.min(box.height, MAX_HEIGHT)) },
    });
    written.push(type);
  }
  await context.close();

  const sizes = readdirSync(OUT).map((name) => ({ name, bytes: statSync(join(OUT, name)).size }));
  console.log(`block-shots: ${written.length} pictures in ${OUT}`);
  if (missing.length) console.log(`block-shots: gallery types without an example: ${missing.join(", ")}`);
  const large = sizes.filter(({ bytes }) => bytes > MAX_BYTES);
  for (const { name, bytes } of large) console.log(`block-shots: ${name} is ${Math.round(bytes / 1024)} KB`);
  expect(missing).toEqual([]);
  expect(large).toEqual([]);
});
