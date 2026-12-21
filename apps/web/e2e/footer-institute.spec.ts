// Slice 016 US2: the footer shows the partner institute's contact from its one record, in both languages, beside
// the site's own contact. Needs the CI stack's seeded site (`seed_cms` writes the Partner institute record).
import { expect, test } from "./helpers/test";

const WHATSAPP = /^https:\/\/wa\.me\/919468739118\?text=/;

test("footer on / shows Shreeji Tutorials with address, hours and WhatsApp", async ({ page }) => {
  await page.goto("/");
  const group = page.getByTestId("footer-institute");
  await expect(group.getByRole("heading", { level: 2 })).toHaveText("Our partner institute");
  await expect(group).toContainText("Shreeji Tutorials");
  await expect(group).toContainText("BM70, Brahmsthali, New Colony, Dungarpur, Rajasthan");
  await expect(group).toContainText("10 am – 8 pm"); // open days are still to confirm: times only
  await expect(group.getByRole("link", { name: /WhatsApp · \+91 94687 39118/ })).toHaveAttribute("href", WHATSAPP);
  // slice 017: the WhatsApp number also takes calls
  await expect(group.getByRole("link", { name: /Call · \+91 94687 39118/ })).toHaveAttribute(
    "href",
    "tel:+919468739118",
  );
});

test("footer on /hi shows the Hindi label, name and hours", async ({ page }) => {
  await page.goto("/hi");
  const group = page.getByTestId("footer-institute");
  await expect(group.getByRole("heading", { level: 2 })).toHaveText("हमारा सहयोगी संस्थान");
  await expect(group).toContainText("श्रीजी ट्यूटोरियल्स");
  await expect(group).toContainText("सुबह 10 बजे – रात 8 बजे");
  const whatsapp = group.getByRole("link", { name: /WhatsApp/ });
  await expect(whatsapp).toHaveAttribute("href", WHATSAPP);
  // the Hindi message differs from the English one
  const english = "https://wa.me/919468739118?text=" + encodeURIComponent("Hello Shreeji Tutorials,");
  expect((await whatsapp.getAttribute("href"))?.startsWith(english)).toBe(false);
});

test("the site's own contact column is unchanged by the partner group", async ({ page }) => {
  await page.goto("/");
  const footer = page.getByRole("contentinfo");
  // the seed sets no social accounts: no empty "Follow us" column (026b FR-006)
  await expect(footer.getByRole("heading", { level: 2, name: "Follow us" })).toHaveCount(0);
  await expect(footer.getByTestId("footer-institute")).toHaveCount(1);
});
