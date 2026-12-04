// Slice 017 US1 + US4: a parent on a phone finds the teachers, programs, address and WhatsApp on /institute, in
// English and Hindi. Needs the CI stack's seeded site (`seed_cms` publishes /institute with the owner's facts).
import { expect, test, type Page } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

const WHATSAPP = /^https:\/\/wa\.me\/919468739118\?text=/;
// the CI stack publishes a gallery sample, so the gallery section shows (testimonials stay hidden: none chosen)
const ORDER = [
  "hero",
  "stats",
  "instructor_spotlight",
  "heading",
  "feature_grid",
  "feature_grid",
  "institute_gallery",
  "cta_banner",
  "faq",
  "contact_map",
];
const TEXT = {
  "/institute": {
    eyebrow: "Our partner institute",
    name: "Shreeji Tutorials",
    where: "Dungarpur, Rajasthan",
    taught: "English, art, animation and game development",
    batches: "April 2027",
    m: en,
    english: "English",
    art: "Art, Animation and Game Development",
    programs: [
      "School English",
      "College English",
      "Sketching, painting and colour theory",
      "Basic animation",
      "Game development",
    ],
    greeting: "https://wa.me/919468739118?text=" + encodeURIComponent("Hello Shreeji Tutorials"),
  },
  "/hi/institute": {
    eyebrow: "हमारा सहयोगी संस्थान",
    name: "श्रीजी ट्यूटोरियल्स",
    where: "डूंगरपुर, राजस्थान",
    taught: "अंग्रेज़ी, कला, एनिमेशन और गेम डेवलपमेंट",
    batches: "अप्रैल 2027",
    m: hi,
    english: "अंग्रेज़ी",
    art: "कला, एनिमेशन और गेम डेवलपमेंट",
    programs: ["स्कूल अंग्रेज़ी", "कॉलेज अंग्रेज़ी", "स्केचिंग, पेंटिंग और रंग सिद्धांत", "बेसिक एनिमेशन", "गेम डेवलपमेंट"],
    greeting: "https://wa.me/919468739118?text=" + encodeURIComponent("नमस्ते"),
  },
} as const;

async function visibleBlocks(page: Page): Promise<string[]> {
  return page
    .locator("main section[data-block]")
    .evaluateAll((els) =>
      els.filter((el) => getComputedStyle(el).display !== "none").map((el) => el.getAttribute("data-block") ?? ""),
    );
}

for (const path of ["/institute", "/hi/institute"] as const) {
  const t = TEXT[path];

  test(`${path} on a phone: the first screen says who, where, what, when, and offers WhatsApp and Call`, async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(path);
    const hero = page.locator('[data-block="hero"]');
    await expect(hero).toContainText(t.eyebrow);
    await expect(hero.getByRole("heading", { level: 1 })).toHaveText(t.name);
    for (const text of [t.where, t.taught, t.batches]) await expect(hero).toContainText(text);
    const whatsapp = hero.getByRole("link", { name: t.m.blocks.contactMap.whatsapp });
    const call = hero.getByRole("link", { name: t.m.blocks.contactMap.call });
    await expect(whatsapp).toHaveAttribute("href", WHATSAPP);
    expect((await whatsapp.getAttribute("href"))?.startsWith(t.greeting)).toBe(true);
    await expect(call).toHaveAttribute("href", "tel:+919468739118");
    for (const button of [whatsapp, call]) {
      const box = await button.boundingBox();
      expect(box && box.y + box.height).toBeLessThanOrEqual(844); // no scrolling needed
    }
  });

  test(`${path}: sections in order, teachers, five programs in two groups, nothing empty or about donations`, async ({
    page,
  }) => {
    await page.goto(path);
    expect(await visibleBlocks(page)).toEqual(ORDER);
    await expect(page.locator('[data-block="instructor_spotlight"]').getByRole("heading", { level: 3 })).toHaveText([
      "Padmja Dixit",
      "Malay Dixit",
    ]);
    await expect(page.getByRole("heading", { level: 3, name: t.english, exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { level: 3, name: t.art })).toBeVisible();
    const cards = page.locator('[data-block="feature_grid"] h4');
    await expect(cards).toHaveText([...t.programs]);
    const asks = page.locator('[data-block="feature_grid"] a');
    await expect(asks).toHaveCount(5);
    for (const href of await asks.evaluateAll((els) => els.map((el) => el.getAttribute("href")))) {
      expect(href).toMatch(WHATSAPP);
    }
    await expect(page.locator('[data-block="upi_donation"], [data-block="goal_progress"]')).toHaveCount(0);
    const fits = await page.evaluate(
      () => document.documentElement.scrollWidth <= document.documentElement.clientWidth,
    );
    expect(fits).toBe(true);
  });

  test(`${path}: visit us shows the address, hours, call and directions without contacting a map service`, async ({
    page,
  }) => {
    const mapRequests: string[] = [];
    page.on("request", (request) => {
      if (/google\.|goo\.gl|maps\.|openstreetmap|mapbox/.test(new URL(request.url()).hostname)) {
        mapRequests.push(request.url());
      }
    });
    await page.goto(path);
    const visit = page.locator('[data-block="contact_map"]');
    await expect(visit.getByRole("heading", { level: 2 })).toHaveText(t.m.blocks.contactMap.visitUs);
    await expect(visit.locator("address")).toContainText(path === "/institute" ? "BM70, Brahmsthali" : "बीएम70");
    await expect(visit).toContainText(path === "/institute" ? "10 am – 8 pm" : "सुबह 10 बजे – रात 8 बजे");
    await expect(visit.getByRole("link", { name: t.m.blocks.contactMap.whatsapp })).toHaveAttribute("href", WHATSAPP);
    await expect(visit.getByRole("link", { name: t.m.blocks.contactMap.call })).toHaveAttribute(
      "href",
      "tel:+919468739118",
    );
    const directions = visit.getByRole("link", { name: new RegExp(t.m.blocks.contactMap.directions) });
    await expect(directions).toHaveAttribute("target", "_blank");
    expect(await directions.getAttribute("href")).toMatch(/^https:\/\/www\.google\.com\/maps\/search\/\?api=1&query=/);
    await expect(visit.locator("iframe")).toHaveCount(0);
    await page.locator("footer").scrollIntoViewIfNeeded();
    await page.waitForLoadState("networkidle");
    expect(mapRequests).toEqual([]);
  });
}

test("the floating WhatsApp button: phone width, institute pages only, never over the last buttons", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/institute");
  const fab = page.getByRole("link", { name: en.institute.fab });
  await expect(fab).toBeVisible();
  await expect(fab).toHaveAttribute("href", WHATSAPP);

  // at the end of the page the last section's buttons sit clear of it
  await page.locator('[data-block="contact_map"]').scrollIntoViewIfNeeded();
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  const fabBox = (await fab.boundingBox())!;
  for (const link of await page.locator('[data-block="contact_map"] a').all()) {
    const box = (await link.boundingBox())!;
    const overlaps =
      box.x < fabBox.x + fabBox.width &&
      fabBox.x < box.x + box.width &&
      box.y < fabBox.y + fabBox.height &&
      fabBox.y < box.y + box.height;
    expect(overlaps).toBe(false);
  }

  await page.setViewportSize({ width: 1280, height: 900 });
  await expect(fab).toBeHidden();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("link", { name: en.institute.fab })).toHaveCount(0);
});

test("without JavaScript every contact link still works", async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto("/institute");
  await expect(page.locator('a[href^="https://wa.me/919468739118"]').first()).toBeVisible();
  await expect(page.locator('a[href="tel:+919468739118"]').first()).toBeVisible();
  await expect(page.locator('[data-block="faq"] details')).toHaveCount(5);
  await context.close();
});
