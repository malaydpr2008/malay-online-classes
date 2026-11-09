// Slice 009: the Donate page and the UPI card (#24). Real UPI apps can't run here: the links and QR
// are checked by value, and the owner checks real phones at wrap-up (research R14).
// Seeded by `seed_donations`: UPI ID test@upi, payee "Malay Online Classes", prefill off.
import AxeBuilder from "@axe-core/playwright";
import { devices, expect, test } from "@playwright/test";

const QUERY = "pa=test@upi&pn=Malay%20Online%20Classes&cu=INR&tn=Donation%20to%20Malay%20Online%20Classes";
const LINK = `upi://pay?${QUERY}`;
// a phone in the Chromium project (a device's browser type can't change inside a file)
const { defaultBrowserType: _browser, ...ANDROID } = devices["Pixel 7"];

test.describe("desktop", () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "desktop-chromium"));

  test("shows the QR open, hides the pay buttons, and passes axe", async ({ page }) => {
    await page.goto("/donate");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Our goals & donate");
    const card = page.getByTestId("upi-card");
    const qr = card.getByRole("img", { name: "QR code to pay Malay Online Classes by UPI" });
    await expect(qr).toBeVisible();
    await expect(card.getByText("Show QR code")).toBeHidden();
    await expect(card.getByRole("link", { name: "Pay with UPI app" })).toBeHidden();
    await expect(card.getByText("₹500")).toBeVisible();
    await expect(card.getByText("Enter the amount in your UPI app.")).toBeVisible();
    await expect(card.getByRole("link", { name: /^Pay ₹/ })).toHaveCount(0);
    const results = await new AxeBuilder({ page }).include("[data-testid=upi-card]").analyze();
    expect(results.violations).toEqual([]);
  });

  test("the QR stays dark on white in the dark theme", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("theme", "dark"));
    await page.goto("/donate");
    const surface = page.getByTestId("upi-card").locator("svg[role=img]").locator("..");
    await expect(surface).toHaveCSS("background-color", "rgb(255, 255, 255)");
    const results = await new AxeBuilder({ page }).include("[data-testid=upi-card]").analyze();
    expect(results.violations).toEqual([]);
  });

  test("Copy puts the UPI ID on the clipboard and says so", async ({ page, context }) => {
    await context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.goto("/donate");
    const card = page.getByTestId("upi-card");
    await card.getByRole("button", { name: "Copy" }).click();
    await expect(card.getByText("Copied")).toBeVisible();
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe("test@upi");
  });

  test("the I-donated link keeps the visit's UTM tags", async ({ page }) => {
    await page.goto("/donate?utm_source=whatsapp&utm_medium=share&utm_campaign=donate");
    await expect(page.getByRole("link", { name: "I donated — tell us" })).toHaveAttribute(
      "href",
      "/donate/tell-us?utm_source=whatsapp&utm_medium=share&utm_campaign=donate",
    );
  });

  test("Hindi page: Hindi labels, same UPI ID", async ({ page }) => {
    await page.goto("/hi/donate");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("हमारे लक्ष्य और सहयोग");
    await expect(page.getByText("UPI आईडी", { exact: true })).toBeVisible();
    await expect(page.getByTestId("upi-card").locator("code")).toHaveText("test@upi");
  });
});

test.describe("Android phone", () => {
  test.use(ANDROID);
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "desktop-chromium"));

  test("one tap from the page: the pay button opens UPI with the site's UPI ID", async ({ page }) => {
    await page.goto("/donate");
    const card = page.getByTestId("upi-card");
    const pay = card.getByRole("link", { name: "Pay with UPI app" });
    await expect(pay).toBeVisible();
    await expect(pay).toHaveAttribute("href", LINK);
    await expect(card.getByRole("link", { name: "Pay with Google Pay" })).toBeHidden();
    // the QR waits behind "Show QR code" on phones
    await expect(card.getByRole("img", { name: /QR code/ })).toBeHidden();
    await card.getByText("Show QR code").click();
    await expect(card.getByRole("img", { name: /QR code/ })).toBeVisible();
  });
});

test.describe("iPhone", () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "mobile-webkit"));

  test("one button per UPI app, and the generic link as Other", async ({ page }) => {
    await page.goto("/donate");
    const card = page.getByTestId("upi-card");
    await expect(card.getByRole("link", { name: "Pay with Google Pay" })).toHaveAttribute(
      "href",
      `gpay://upi/pay?${QUERY}`,
    );
    await expect(card.getByRole("link", { name: "Pay with PhonePe" })).toHaveAttribute(
      "href",
      `phonepe://pay?${QUERY}`,
    );
    await expect(card.getByRole("link", { name: "Pay with Paytm" })).toHaveAttribute("href", `paytmmp://pay?${QUERY}`);
    await expect(card.getByRole("link", { name: "Other UPI app" })).toHaveAttribute("href", LINK);
    await expect(card.getByRole("link", { name: "Pay with UPI app" })).toBeHidden();
  });
});
