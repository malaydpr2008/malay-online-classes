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

test.describe("I donated (US3)", () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "desktop-chromium"));

  test("from the card to the form, with the visit's UTM; a full report says thanks", async ({ page }) => {
    await page.goto("/donate?utm_source=whatsapp&utm_medium=share&utm_campaign=donate");
    await page.getByRole("link", { name: "I donated — tell us" }).click();
    await expect(page).toHaveURL(/\/donate\/tell-us\?utm_source=whatsapp&utm_medium=share&utm_campaign=donate$/);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Tell us about your donation");
    const sent = page.waitForRequest((request) => request.url().endsWith("/api/v1/donations/intents/"));
    await page.getByLabel("Amount (₹)").fill("500");
    await page.getByLabel("Name", { exact: true }).fill("E2E donor");
    await page.getByLabel("Message", { exact: true }).fill("Keep going!");
    await page.getByLabel("Show my name and message on the supporters wall").check();
    await page.getByRole("button", { name: "Send" }).click();
    const body = (await sent).postDataJSON() as Record<string, unknown>;
    expect(body).toMatchObject({
      amount: "500",
      name: "E2E donor",
      show_on_wall: true,
      utm_source: "whatsapp",
      utm_campaign: "donate",
      website: "",
    });
    await expect(page.getByTestId("tell-us-thanks")).toContainText("Thank you for supporting free learning!");
  });

  test("an empty report is fine", async ({ page }) => {
    await page.goto("/donate/tell-us");
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByTestId("tell-us-thanks")).toBeVisible();
  });

  test("a bad amount is explained next to the field; axe clean", async ({ page }) => {
    await page.goto("/donate/tell-us");
    await page.getByLabel("Amount (₹)").fill("0");
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByText("Enter an amount from ₹1 to ₹10,00,000")).toBeVisible();
    await expect(page.getByLabel("Amount (₹)")).toHaveAttribute("aria-invalid", "true");
    const results = await new AxeBuilder({ page }).include("main").analyze();
    expect(results.violations).toEqual([]);
  });

  test("when the limit is reached the Donor is asked to try later", async ({ page }) => {
    await page.route("**/api/v1/donations/intents/", (route) => route.fulfill({ status: 429, body: "" }));
    await page.goto("/donate/tell-us");
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByTestId("tell-us-form").getByRole("alert")).toHaveText("Please try again later.");
  });

  test("Hindi form", async ({ page }) => {
    await page.goto("/hi/donate/tell-us");
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("अपने दान के बारे में बताएँ");
    await expect(page.getByRole("button", { name: "भेजें" })).toBeVisible();
  });
});

test.describe("supporters wall (US4)", () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "desktop-chromium"));

  test("shows only approved donors, never an amount", async ({ page }) => {
    await page.goto("/donate");
    const wall = page.getByTestId("supporters-wall");
    await expect(wall.getByText("Sample supporter A")).toBeVisible();
    await expect(wall.getByText("Sample supporter B")).toBeVisible();
    await expect(wall.getByText("Sample supporter C")).toHaveCount(0); // waiting for review
    await expect(wall.getByText("Sample supporter D")).toHaveCount(0); // flagged, not approved
    await expect(wall.getByText("Private donor 1")).toHaveCount(0); // didn't ask to be shown
    expect(await wall.textContent()).not.toContain("₹");
  });
});

test.describe("gentle prompts (US5)", () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "desktop-chromium"));

  test("home: the compact card before the FAQ, no QR and no donation script", async ({ page }) => {
    const scripts: string[] = [];
    page.on("request", (request) => request.resourceType() === "script" && scripts.push(request.url()));
    await page.goto("/");
    const card = page.getByTestId("upi-compact");
    await expect(card).toBeVisible();
    await expect(card.getByRole("link", { name: "Ways to give" })).toHaveAttribute("href", "/donate");
    await expect(card.getByRole("img")).toHaveCount(0);
    await expect(card.getByText("₹500")).toHaveCount(0);
    // the FAQ comes right after it
    const order = await page
      .locator("section[data-block]")
      .evaluateAll((sections) => sections.map((section) => section.getAttribute("data-block")));
    expect(order.slice(-2)).toEqual(["upi_donation", "faq"]);
    expect(scripts.filter((url) => /donat/i.test(url))).toEqual([]);
  });

  test("home on a phone: the compact card offers the UPI app", async ({ browser }) => {
    const context = await browser.newContext({ ...ANDROID });
    const page = await context.newPage();
    await page.goto("/");
    await expect(page.getByTestId("upi-compact").getByRole("link", { name: "Pay with UPI app" })).toHaveAttribute(
      "href",
      LINK,
    );
    await context.close();
  });

  test("a masterclass page invites support too", async ({ page }) => {
    await page.goto("/masterclass/thinking-with-shapes");
    await expect(page.getByTestId("support-card").getByRole("link", { name: "Donate" })).toHaveAttribute(
      "href",
      "/donate",
    );
  });

  test("a course page invites support, in both languages", async ({ page }) => {
    await page.goto("/courses/algebra-basics");
    const card = page.getByTestId("support-card");
    await expect(card.getByRole("heading", { name: "Support free learning" })).toBeVisible();
    await expect(card.getByRole("link", { name: "Donate" })).toHaveAttribute("href", "/donate");
    await page.goto("/hi/courses/algebra-basics");
    await expect(page.getByTestId("support-card").getByRole("link", { name: "दान करें" })).toHaveAttribute(
      "href",
      "/hi/donate",
    );
  });
});
