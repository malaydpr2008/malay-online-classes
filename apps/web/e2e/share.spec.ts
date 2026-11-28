// Slice 008 US2/US4: the Share button on content pages (FR-007–FR-013, research R4).
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "./helpers/test";

const COURSE = "/courses/algebra-basics";
const VIDEO_LESSON = "/courses/shapes-on-video/shapes-video";

/** Replace the device share sheet with a stub that resolves (or rejects) and records its calls. */
async function stubNativeShare(page: Page, outcome: "resolve" | "reject") {
  await page.addInitScript((result) => {
    const calls: unknown[] = [];
    Object.defineProperty(window, "__shareCalls", { value: calls });
    Object.defineProperty(Navigator.prototype, "share", {
      configurable: true,
      value: (data: unknown) => {
        calls.push(data);
        return result === "resolve" ? Promise.resolve() : Promise.reject(new DOMException("cancel", "AbortError"));
      },
    });
  }, outcome);
}

/** Click Share once the island has hydrated (it marks the bar `data-share-ready`). */
async function openShare(page: Page, name?: string) {
  await expect(page.locator("[data-share-ready]").first()).toBeAttached({ timeout: 30_000 });
  await (name ? page.getByRole("button", { name }) : page.getByTestId("share-button")).click();
}

function utm(href: string | null) {
  const url = new URL(href!);
  return Object.fromEntries([...url.searchParams].filter(([key]) => key.startsWith("utm_") || key === "t"));
}

test.describe("desktop", () => {
  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "desktop-chromium"));

  test("WhatsApp and Facebook links carry the message and UTM tags", async ({ page }) => {
    await page.goto(COURSE);
    await openShare(page);
    const sheet = page.getByTestId("share-sheet");
    await expect(sheet).toBeVisible();
    const whatsapp = await sheet.getByRole("link", { name: "WhatsApp" }).getAttribute("href");
    const text = new URL(whatsapp!).searchParams.get("text")!;
    expect(text).toMatch(/^Algebra basics — free course by Malay Online Classes https?:\/\//);
    expect(utm(text.slice(text.indexOf("http")))).toEqual({
      utm_source: "whatsapp",
      utm_medium: "share",
      utm_campaign: "courses/algebra-basics",
    });
    const facebook = await sheet.getByRole("link", { name: "Facebook" }).getAttribute("href");
    expect(utm(new URL(facebook!).searchParams.get("u"))).toMatchObject({ utm_source: "facebook" });
  });

  test("Copy link copies the tagged URL and says so", async ({ page, context }) => {
    await context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.goto(COURSE);
    await openShare(page);
    await page.getByRole("button", { name: "Copy link" }).click();
    await expect(page.getByTestId("share-sheet").getByRole("status")).toHaveText("Link copied");
    const copied = await page.evaluate(() => navigator.clipboard.readText());
    expect(new URL(copied).pathname).toBe(COURSE);
    expect(utm(copied)).toMatchObject({ utm_source: "copy", utm_medium: "share" });
  });

  test("a refused clipboard selects the link instead", async ({ page }) => {
    await page.addInitScript(() => {
      Object.defineProperty(navigator, "clipboard", {
        value: { writeText: () => Promise.reject(new Error("denied")) },
      });
    });
    await page.goto(COURSE);
    await openShare(page);
    await page.getByRole("button", { name: "Copy link" }).click();
    const sheet = page.getByTestId("share-sheet");
    await expect(sheet.getByRole("status")).toHaveText("Couldn't copy. Select the link below.");
    await expect(sheet.getByLabel("Link to share")).toBeFocused();
  });

  test("keyboard: open, Escape closes and focus returns to Share; no axe violations", async ({ page }) => {
    await page.goto(COURSE);
    const button = page.getByTestId("share-button");
    await expect(page.locator("[data-share-ready]")).toBeAttached({ timeout: 30_000 });
    await button.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByTestId("share-sheet")).toBeVisible();
    const results = await new AxeBuilder({ page }).include('[data-testid="share-sheet"]').analyze();
    expect(results.violations).toEqual([]);
    await page.keyboard.press("Escape");
    await expect(page.getByTestId("share-sheet")).toBeHidden();
    await expect(button).toBeFocused();
  });

  test("a video lesson can share the current time", async ({ page }) => {
    await page.goto(VIDEO_LESSON);
    // the island must be listening before the player reports a time
    await expect(page.locator("[data-share-ready]")).toBeAttached({ timeout: 30_000 });
    await page.evaluate(() => window.dispatchEvent(new CustomEvent("moc:video-time", { detail: { time: 754.4 } })));
    await openShare(page);
    const start = page.getByRole("checkbox", { name: "Start at 12:34" });
    await start.check();
    await expect(page.getByLabel("Link to share")).toHaveValue(/[?&]t=754(&|$)/);
  });

  test("Hindi pages share Hindi text and /hi/ links", async ({ page }) => {
    await page.goto(`/hi${COURSE}`);
    await openShare(page, "शेयर करें");
    const text = new URL(
      (await page.getByTestId("share-sheet").getByRole("link", { name: "WhatsApp" }).getAttribute("href"))!,
    ).searchParams.get("text")!;
    expect(text).toContain("का निःशुल्क कोर्स");
    expect(text).toContain(`/hi${COURSE}?`);
  });

  test("a WhatsApp share is counted once, anonymously", async ({ page, context }) => {
    await page.goto(COURSE);
    await openShare(page);
    const recorded = page.waitForRequest((r) => r.url().endsWith("/api/v1/share-events/") && r.method() === "POST");
    const popup = context.waitForEvent("page");
    await page.getByTestId("share-sheet").getByRole("link", { name: "WhatsApp" }).click();
    const request = await recorded;
    expect(request.postDataJSON()).toMatchObject({ kind: "course", channel: "whatsapp", language: "en" });
    expect((await request.response())?.status()).toBe(204);
    await (await popup).close();
  });

  test("sharing still works when counting fails", async ({ page, context }) => {
    await context.grantPermissions(["clipboard-read", "clipboard-write"]);
    await page.route("**/api/v1/share-events/", (route) => route.fulfill({ status: 500, body: "down" }));
    await page.goto(COURSE);
    await openShare(page);
    await page.getByRole("button", { name: "Copy link" }).click();
    await expect(page.getByTestId("share-sheet").getByRole("status")).toHaveText("Link copied");
  });

  test("only content pages have a Share button", async ({ page }) => {
    for (const path of ["/", "/courses", "/legal/privacy"]) {
      await page.goto(path);
      await expect(page.getByTestId("share-button"), path).toHaveCount(0);
    }
    for (const path of ["/paths/first-steps", "/answers/demo-q01"]) {
      await page.goto(path);
      await expect(page.getByTestId("share-button"), path).toHaveCount(1);
    }
  });
});

test.describe("mobile", () => {
  test("a cancelled device share is not counted", async ({ page }, testInfo) => {
    test.skip(testInfo.project.name !== "mobile-webkit");
    await stubNativeShare(page, "reject");
    const requests: string[] = [];
    page.on("request", (r) => r.url().includes("/api/v1/share-events/") && requests.push(r.url()));
    await page.goto(COURSE);
    await openShare(page);
    await page.waitForTimeout(500);
    expect(requests).toEqual([]);
  });

  test.beforeEach(({}, testInfo) => test.skip(testInfo.project.name !== "mobile-webkit"));

  test("Share opens the device's share sheet with a native-tagged link", async ({ page }) => {
    await stubNativeShare(page, "resolve");
    await page.goto(COURSE);
    await openShare(page);
    await expect(page.getByTestId("share-sheet")).toBeHidden();
    const calls = (await page.evaluate(() => (window as unknown as { __shareCalls: unknown[] }).__shareCalls)) as {
      url: string;
      title: string;
    }[];
    expect(calls).toHaveLength(1);
    expect(calls[0]!.title).toBe("Algebra basics");
    expect(utm(calls[0]!.url)).toMatchObject({ utm_source: "native", utm_campaign: "courses/algebra-basics" });
  });
});
