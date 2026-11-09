// Slice 009 US2: the seeded About page (instructor spotlight #9) and the Donate page's goals (#25)
// and timeline (#11), in English and Hindi. Logo strip (#30) is covered by the /dev/blocks gallery.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "desktop-chromium"));

test("About: intro, the teachers from the course library, a call to action; axe clean", async ({ page }) => {
  await page.goto("/about");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("About us");
  await expect(page.getByRole("heading", { name: "Our teachers" })).toBeVisible();
  // seed_courses creates at least one instructor; the spotlight shows them as cards
  await expect(page.locator("[data-block=instructor_spotlight] h3").first()).toBeVisible();
  await expect(page.getByRole("link", { name: "Browse free courses" })).toBeVisible();
  const results = await new AxeBuilder({ page }).include("main").analyze();
  expect(results.violations).toEqual([]);
});

test("About in Hindi", async ({ page }) => {
  await page.goto("/hi/about");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("हमारे बारे में");
  await expect(page.getByRole("heading", { name: "हमारे शिक्षक" })).toBeVisible();
});

test("the footer links to About and Donate", async ({ page }) => {
  await page.goto("/");
  const footer = page.getByRole("contentinfo");
  await expect(footer.getByRole("link", { name: "About us" })).toHaveAttribute("href", "/about");
  await expect(footer.getByRole("link", { name: "Donate" })).toHaveAttribute("href", "/donate");
});

test("Donate: goal progress and the timeline with written statuses", async ({ page }) => {
  await page.goto("/donate");
  const bar = page.getByRole("progressbar", { name: "Keep every course free this year" });
  await expect(bar).toHaveAttribute("aria-valuenow", "0");
  await expect(bar).toHaveAttribute("aria-valuetext", "₹0 of ₹50,000 (0%)");
  const timeline = page.locator("[data-block=timeline]");
  await expect(timeline.getByText("Done").first()).toBeVisible();
  await expect(timeline.getByText("In progress")).toBeVisible();
  await expect(timeline.getByText("Planned")).toBeVisible();
  const results = await new AxeBuilder({ page }).include("main").analyze();
  expect(results.violations).toEqual([]);
});

test("Donate in Hindi: goal amounts in Hindi wording", async ({ page }) => {
  await page.goto("/hi/donate");
  await expect(page.getByText("₹50,000 में से ₹0")).toBeVisible();
});
