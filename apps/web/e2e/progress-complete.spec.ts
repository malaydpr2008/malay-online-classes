// Slice 005 US2 (SC-003, SC-007): completion, ticks, course progress, undo and the next-lesson countdown.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";
import { ready, signUpAndVerify } from "./helpers/account";
import {
  ARTICLE,
  currentRow,
  pressPlay,
  playTo,
  stubYouTube,
  YOUTUBE_DURATION,
  YOUTUBE_LESSON,
} from "./helpers/progress";

const VIDEO_WITH_NEXT = "/courses/shapes-on-video/shapes-video";

/** The moment a video ends, without playing one: this is the event the player sends. */
async function videoEnds(page: Page) {
  await page.evaluate(() =>
    window.dispatchEvent(new CustomEvent("moc:video-state", { detail: { state: "ended", time: 20, duration: 20 } })),
  );
}

test("a video completes at 90%, ticks the curriculum and moves course progress", async ({ page, isMobile }) => {
  await stubYouTube(page);
  await signUpAndVerify(page, "complete");
  await ready(page, YOUTUBE_LESSON);
  await pressPlay(page);
  const below = await (await playTo(page, Math.floor(YOUTUBE_DURATION * 0.89))).json();
  expect(below.completed_at).toBeNull();
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "false");

  await ready(page, YOUTUBE_LESSON);
  await pressPlay(page);
  const above = await (await playTo(page, Math.ceil(YOUTUBE_DURATION * 0.91))).json();
  expect(above.completed_at).not.toBeNull();
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  await expect(currentRow(page)).toHaveAttribute("data-done", "");
  if (!isMobile)
    await expect(page.locator("aside li[data-lesson-key]:has(a[aria-current=page]) [data-tick]")).toBeVisible();
});

test("Mark complete and undo, on an article; the tick follows into Hindi", async ({ page, isMobile }) => {
  await signUpAndVerify(page, "manual");
  await ready(page, ARTICLE);
  const button = page.getByTestId("mark-complete");
  await expect(button).toHaveText("Mark complete");
  await button.click();
  await expect(button).toHaveAttribute("aria-pressed", "true");
  await expect(button).toHaveText("Completed: undo");
  if (!isMobile) await expect(page.locator("aside").getByTestId("course-progress")).toContainText("1 of");

  await ready(page, `/hi${ARTICLE}`);
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByTestId("mark-complete")).toHaveText("पूरा हुआ: वापस लें");

  await page.getByTestId("mark-complete").click();
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "false");
});

test("scrolling to the end of an article completes it", async ({ page }) => {
  await signUpAndVerify(page, "scroll");
  await ready(page, ARTICLE);
  await page.evaluate(() => {
    const body = document.getElementById("lesson-notes") as HTMLElement;
    body.scrollIntoView({ block: "end" });
    window.dispatchEvent(new Event("scroll"));
  });
  await expect(page.getByTestId("mark-complete")).toHaveAttribute("aria-pressed", "true", { timeout: 10_000 });
});

test("the next-lesson countdown runs for 5 s and can be cancelled by keyboard", async ({ page }) => {
  await ready(page, VIDEO_WITH_NEXT);
  await videoEnds(page);
  const countdown = page.getByTestId("next-countdown");
  await expect(countdown).toContainText(/Next lesson in [1-5] s/);
  await expect(countdown.getByRole("button", { name: "Cancel" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(countdown).toBeHidden();
  await page.waitForTimeout(5500);
  await expect(page).toHaveURL(new RegExp(`${VIDEO_WITH_NEXT}$`));

  await videoEnds(page);
  await expect(countdown).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(countdown).toBeHidden();

  await videoEnds(page);
  await expect(page).toHaveURL(new RegExp(`${YOUTUBE_LESSON}$`), { timeout: 10_000 });
});

test("the last lesson of a course has no countdown", async ({ page }) => {
  await ready(page, YOUTUBE_LESSON);
  await videoEnds(page);
  await page.waitForTimeout(300);
  await expect(page.getByTestId("next-countdown")).toHaveCount(0);
  await expect(page.getByRole("link", { name: /Back to the course/i })).toBeVisible();
});

for (const [name, path] of [
  ["English", VIDEO_WITH_NEXT],
  ["Hindi", `/hi${VIDEO_WITH_NEXT}`],
] as const) {
  test(`footer and countdown pass axe (${name})`, async ({ page }) => {
    await ready(page, path);
    await videoEnds(page);
    await expect(page.getByTestId("next-countdown")).toBeVisible();
    for (const theme of ["light", "dark"]) {
      await page.evaluate((value) => {
        document.documentElement.classList.remove("light", "dark");
        document.documentElement.classList.add(value);
      }, theme);
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
      const serious = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
      expect(serious.map((v) => v.id)).toEqual([]);
    }
  });
}
