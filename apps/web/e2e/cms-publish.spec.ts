// Slice 002 US2 / SC-001: an admin edits the home page in /cms-admin/, publishes, and the public
// site shows the change within 10 s. Needs the compose.ci.yml stack (worker + revalidation webhook).
import { type Browser, expect, type Page, test } from "@playwright/test";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "admin flows run once (desktop Chromium)");
test.describe.configure({ mode: "serial" }); // both tests edit the shared home page

const PUBLISH_DEADLINE_MS = 10_000;
const HERO_TITLE = 'input[name="body-0-value-title"]';

async function homeId(page: Page): Promise<number> {
  const response = await page.request.get("/api/v1/cms/pages/resolve/?path=/&locale=en");
  return (await response.json()).id;
}

/** Click an action in the editor's footer menu (some live in a dropdown). */
async function footerAction(page: Page, name: string) {
  await page.locator(`button[name="${name}"]`).evaluate((button: HTMLButtonElement) => button.click());
}

/** A fresh visitor (no cookies) polls the public page until `text` is the hero headline. */
async function visibleWithin(browser: Browser, path: string, text: string, deadlineMs: number) {
  const visitor = await (await browser.newContext()).newPage();
  const started = Date.now();
  for (;;) {
    await visitor.goto(path);
    const headline = (await visitor.locator('[data-block="hero"] h1').textContent())?.trim();
    if (headline === text) return Date.now() - started;
    if (Date.now() - started > deadlineMs)
      throw new Error(`"${text}" not visible after ${deadlineMs} ms (saw "${headline}")`);
    await visitor.waitForTimeout(500);
  }
}

async function publishHeroTitle(page: Page, id: number, title: string) {
  await page.goto(`/cms-admin/pages/${id}/edit/`);
  const input = page.locator(HERO_TITLE);
  await expect(input).toBeVisible();
  const previous = await input.inputValue();
  await input.fill(title);
  await footerAction(page, "action-publish");
  await expect(page.locator(".messages, [role='status']").first()).toContainText(/published/i);
  return previous;
}

test("admin publishes a new home headline → visible on the site within 10 s; Hindi unchanged", async ({
  browser,
  page,
}) => {
  test.setTimeout(150_000);
  await staffWithTwoFactor(page, "Admin");
  await expect(page).toHaveURL(/\/cms-admin\/$/);

  const id = await homeId(page);
  const hindiBefore = await (await browser.newPage()).goto("/hi").then((r) => r!.text());
  const headline = `Learn with us ${Date.now()}`;

  const original = await publishHeroTitle(page, id, headline);
  const elapsed = await visibleWithin(browser, "/", headline, PUBLISH_DEADLINE_MS);
  test.info().annotations.push({ type: "publish-to-visible-ms", description: String(elapsed) });

  // the Hindi page is a separate translation: untouched until it is updated and published
  const hindiNow = await (await browser.newPage()).goto("/hi").then((r) => r!.text());
  expect(hindiNow).not.toContain(headline);
  expect(hindiNow.match(/<h1[^>]*>([^<]*)/)?.[1]).toBe(hindiBefore.match(/<h1[^>]*>([^<]*)/)?.[1]);

  // the change is in the page history with the editor's name
  await page.goto(`/cms-admin/pages/${id}/history/`);
  await expect(
    page
      .locator("table")
      .getByText(/Admin Tester/)
      .first(),
  ).toBeVisible();

  // restore the seeded headline for the other specs
  await publishHeroTitle(page, id, original);
  await visibleWithin(browser, "/", original, PUBLISH_DEADLINE_MS);
});

test("content editor can save and submit for review, but not publish", async ({ page }) => {
  test.setTimeout(120_000);
  await staffWithTwoFactor(page, "Content Editor");
  await page.goto(`/cms-admin/pages/${await homeId(page)}/edit/`);
  await expect(page.locator(HERO_TITLE)).toBeVisible();
  await expect(page.locator('button[name="action-submit"]')).toHaveCount(1);
  await expect(page.locator('button[name="action-publish"]')).toHaveCount(0);
});
