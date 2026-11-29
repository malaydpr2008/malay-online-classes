// Slice 016 US4: donations are easy to find but never in the way (research R7). Needs the CI stack's seed
// (`seed_cms`, `seed_courses`, `seed_donations`: a test UPI ID).
import { expect, type Page, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };

const COURSE = "/courses/algebra-basics";
const LAST_LESSON = `${COURSE}/two-step-equations`;
const OTHER_LESSON = `${COURSE}/like-terms`;

async function gotoReady(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
}

for (const width of [360, 1280]) {
  test(`home at ${width} px: the compact strip sits before the FAQ, no taller than a row of course cards`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    const order = await page
      .locator("main section[data-block]")
      .evaluateAll((sections) => sections.map((section) => section.getAttribute("data-block")));
    expect(order.slice(-2)).toEqual(["upi_donation", "faq"]);

    const strip = page.getByTestId("upi-compact");
    await expect(strip).toBeVisible();
    await expect(strip.getByRole("img")).toHaveCount(0); // no QR in the compact strip
    await expect(strip.getByText("₹500")).toHaveCount(0); // no amounts

    const cards = page.locator('main section[data-block="course_carousel"] li');
    if ((await cards.count()) === 0) {
      test.info().annotations.push({ type: "note", description: "no featured courses seeded: height not compared" });
      return;
    }
    const card = await cards.first().boundingBox();
    const box = await strip.boundingBox();
    expect(box!.height).toBeLessThanOrEqual(card!.height);
  });
}

test("the last lesson ends with one support line; other lessons and the course page don't change", async ({ page }) => {
  await page.goto(LAST_LESSON);
  const line = page.getByTestId("support-line");
  await expect(line).toHaveCount(1);
  await expect(line).toContainText(en.donate.supportLine.text);
  await expect(line.getByRole("link", { name: en.donate.supportLine.cta })).toHaveAttribute("href", "/donate");

  await page.goto(OTHER_LESSON);
  await expect(page.getByTestId("support-line")).toHaveCount(0);

  await page.goto(COURSE);
  await expect(page.getByTestId("support-card")).toBeVisible();
});

test("the last lesson's support line is in Hindi on /hi", async ({ page }) => {
  await page.goto(`/hi${LAST_LESSON}`);
  await expect(page.getByTestId("support-line").getByRole("link", { name: "मुफ़्त कक्षाओं का साथ दें" })).toHaveAttribute(
    "href",
    "/hi/donate",
  );
});

test("desktop: Donate is in the header and the footer", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await expect(page.getByRole("banner").getByRole("link", { name: en.nav.donate })).toHaveAttribute("href", "/donate");
  await expect(page.getByRole("contentinfo").getByRole("link", { name: en.nav.donate })).toHaveAttribute(
    "href",
    "/donate",
  );
});

test("phone: Donate is in the Menu, and nothing pops up on load or while scrolling", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await gotoReady(page, "/");
  const openDialogs = page.locator("dialog[open], [role=dialog]:visible");
  await expect(openDialogs).toHaveCount(0);
  await page.evaluate(() => window.scrollBy(0, 4000)); // mobile WebKit has no mouse wheel
  await page.waitForTimeout(500);
  await expect(openDialogs).toHaveCount(0);

  await page
    .getByRole("navigation", { name: en.nav.tabBarLabel })
    .getByRole("button", { name: en.common.menu })
    .click();
  const menu = page.getByRole("dialog", { name: en.common.menu });
  await expect(menu.getByRole("link", { name: en.nav.donate })).toHaveAttribute("href", "/donate");
});
