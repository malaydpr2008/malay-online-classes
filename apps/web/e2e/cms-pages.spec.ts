// Slice 002 US5: standard and legal pages, the Hindi fallback, CMS navigation and the site-wide
// announcement (needs the compose.ci.yml stack: content is changed through `manage.py shell`).
import { type Browser, expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { manage } from "./helpers/account";

test.skip(({ browserName }) => browserName === "webkit", "content-changing flows run once (desktop Chromium)");
test.describe.configure({ mode: "serial" });

const DEADLINE_MS = 10_000;

function shell(...lines: string[]) {
  return manage("shell", "-c", lines.join("\n"));
}

/** Polls `path` in a fresh context until `check` passes; returns the elapsed milliseconds. */
async function within(browser: Browser, path: string, check: (html: string) => boolean) {
  const page = await (await browser.newContext()).newPage();
  const started = Date.now();
  for (;;) {
    const html = (await (await page.goto(path))?.text()) ?? "";
    if (check(html)) return Date.now() - started;
    if (Date.now() - started > DEADLINE_MS) throw new Error(`${path}: change not visible after ${DEADLINE_MS} ms`);
    await page.waitForTimeout(500);
  }
}

test("a page without a Hindi translation: English content with a Hindi notice, marked as English", async ({ page }) => {
  shell(
    "from cms.models import HomePage, StandardPage",
    "home = HomePage.objects.get(locale__language_code='en')",
    "if not StandardPage.objects.filter(slug='e2e-english-only').exists():",
    "    p = StandardPage(title='English only page', slug='e2e-english-only', body=[{'type': 'rich_text', 'value': {'body': '<p>Only in English.</p>'}}])",
    "    home.add_child(instance=p)",
    "    p.save_revision().publish()",
  );
  await page.goto("/e2e-english-only");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("English only page");
  await expect(page.getByTestId("fallback-notice")).toHaveCount(0);

  await page.goto("/hi/e2e-english-only");
  await expect(page.locator("html")).toHaveAttribute("lang", "hi");
  await expect(page.getByTestId("fallback-notice")).toHaveText(hi.cms.onlyIn.en);
  await expect(page.locator('[data-page-type="standard"]')).toHaveAttribute("lang", "en");
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
  // slice 008 (R10): a fallback is canonical to the English page, and neither version claims a Hindi twin
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", /\/e2e-english-only$/);
  await expect(page.locator('link[rel="canonical"]')).not.toHaveAttribute("href", /\/hi\//);
  await expect(page.locator('link[rel="alternate"][hreflang]')).toHaveCount(0);
  await page.goto("/e2e-english-only");
  await expect(page.locator('link[rel="alternate"][hreflang]')).toHaveCount(0);
});

test("unknown paths are 404", async ({ page }) => {
  expect((await page.goto("/no-such-page-e2e"))?.status()).toBe(404);
});

test("legal pages come from the CMS with their version, in both languages", async ({ page }) => {
  await page.goto("/legal/privacy");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Privacy notice");
  await expect(page.getByText(/^Version 1\.0 · Last updated/)).toBeVisible();
  await page.getByRole("contentinfo").getByRole("link", { name: "Contact", exact: true }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Contact us");
  await expect(page.locator('main a[href^="mailto:"]')).toHaveText("support@malayonlineclasses.in");
  await page.goto("/hi/legal/terms");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("उपयोग के नियम");
  await page.goto("/auth/signup");
  await expect(page.locator('a[href="/legal/terms"]').first()).toBeAttached();
});

test("a navigation change reaches every page within 10 s", async ({ browser }) => {
  const label = `E2E link ${Date.now()}`;
  shell(
    "from cms.models import NavigationMenu",
    "m = NavigationMenu.objects.get(locale__language_code='en')",
    `m.items = [*m.items.raw_data, {'type': 'link', 'value': {'label': '${label}', 'page': None, 'url': '/e2e-english-only'}}]`,
    "m.save()",
  );
  try {
    const elapsed = await within(browser, "/legal/privacy", (html) => html.includes(label));
    test.info().annotations.push({ type: "nav-to-visible-ms", description: String(elapsed) });
  } finally {
    shell(
      "from cms.models import NavigationMenu",
      "m = NavigationMenu.objects.get(locale__language_code='en')",
      "m.items = [item for item in m.items.raw_data if not item['value']['label'].startswith('E2E link')]",
      "m.save()",
    );
  }
});

test("site-wide announcement: shown above the header, dismissal remembered, no layout shift", async ({
  browser,
  page,
}) => {
  const message = `E2E announcement ${Date.now()}`;
  shell(
    "from datetime import timedelta",
    "from django.utils import timezone",
    "from wagtail.models import Locale",
    "from cms.models import Announcement",
    `Announcement.objects.create(locale=Locale.objects.get(language_code='en'), message='${message}', level='urgent', starts_at=timezone.now() - timedelta(minutes=1), ends_at=timezone.now() + timedelta(hours=1))`,
  );
  try {
    await within(browser, "/", (html) => html.includes(message));
    await page.goto("/");
    const bar = page.getByRole("region", { name: message });
    await expect(bar).toBeVisible();
    await bar.getByRole("button", { name: en.blocks.announcement.dismiss }).click();
    await expect(bar).toBeHidden();

    await page.reload();
    await expect(page.getByRole("region", { name: message })).toBeHidden();
    const shift = await page.evaluate(
      () =>
        new Promise<number>((resolve) => {
          let total = 0;
          new PerformanceObserver((list) => {
            for (const entry of list.getEntries() as (PerformanceEntry & { value: number })[]) total += entry.value;
          }).observe({ type: "layout-shift", buffered: true });
          setTimeout(() => resolve(total), 500);
        }),
    );
    expect(shift).toBeLessThan(0.01);
  } finally {
    shell(
      "from cms.models import Announcement",
      "Announcement.objects.filter(message__startswith='E2E announcement').delete()",
    );
  }
});
