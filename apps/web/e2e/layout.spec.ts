// Slice 018a: layout tools. US1 — Section layouts respond to the width they have (research R6), stack in order
// on phones and never overflow. Uses the /dev/blocks samples (a build with NEXT_PUBLIC_DEV_ROUTES=true, the
// compose.ci.yml stack).
import { expect, test } from "./helpers/test";

test.skip(({ browserName }) => browserName === "webkit", "layout checks run once (desktop Chromium)");

const cells = (page: import("@playwright/test").Page, label: string) =>
  page.locator(`[data-gallery-sample="section:${label}:default"] [data-section-grid] > div`);

test("Section columns stack in order on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/dev/blocks");
  const columns = cells(page, "2-1");
  await expect(columns).toHaveCount(2);
  const [first, second] = [await columns.nth(0).boundingBox(), await columns.nth(1).boundingBox()];
  expect(first!.y).toBeLessThan(second!.y);
  expect(Math.abs(first!.x - second!.x)).toBeLessThan(2);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("Section columns sit side by side on a desktop, in their proportions", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("/dev/blocks");
  const twoThirds = cells(page, "2-1");
  const [wide, narrow] = [await twoThirds.nth(0).boundingBox(), await twoThirds.nth(1).boundingBox()];
  expect(Math.abs(wide!.y - narrow!.y)).toBeLessThan(2);
  expect(wide!.width / narrow!.width).toBeGreaterThan(1.8);
  expect(wide!.width / narrow!.width).toBeLessThan(2.2);
  const quarters = cells(page, "1-1-1-1");
  const boxes = await Promise.all([0, 1, 2, 3].map((i) => quarters.nth(i).boundingBox()));
  expect(new Set(boxes.map((b) => Math.round(b!.y))).size).toBe(1);
});

test("four quarters show as two by two at tablet width", async ({ page }) => {
  await page.setViewportSize({ width: 820, height: 1000 });
  await page.goto("/dev/blocks");
  const quarters = cells(page, "1-1-1-1");
  const boxes = await Promise.all([0, 1, 2, 3].map((i) => quarters.nth(i).boundingBox()));
  const rows = new Set(boxes.map((b) => Math.round(b!.y)));
  expect(rows.size).toBe(2);
});
