// Slice 002 US3 / SC-006: the website renders an unsaved draft from a preview token; the public page
// is untouched, the preview is never indexed, and invalid tokens show "expired". Needs compose.ci.yml.
import { expect, test } from "./helpers/test";
import { budget } from "./helpers/gate";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { manage } from "./helpers/account";

test.skip(({ browserName }) => browserName === "webkit", "runs once (desktop Chromium)");

/** What the admin's preview button does: an in-memory edit → PagePreview token (not saved, not published). */
function draftToken(language: "en" | "hi", headline: string): string {
  const code = [
    "from cms.models import HomePage",
    `p = HomePage.objects.get(locale__language_code="${language}")`,
    `p.body = [{"type": "hero", "value": {"variant": "centered", "title": "${headline}"}}]`,
    "print('TOKEN=' + p.create_page_preview().token)",
  ].join("; ");
  const output = manage("shell", "-c", code);
  return output.match(/TOKEN=(\S+)/)![1]!;
}

test("a draft renders in preview only, with noindex; the public home is unchanged", async ({ page }) => {
  const headline = `Draft headline ${Date.now()}`;
  const token = draftToken("en", headline);
  const started = Date.now();
  const response = await page.goto(`/cms-preview?content_type=cms.homepage&token=${encodeURIComponent(token)}`);
  await expect(page.locator('[data-block="hero"] h1')).toHaveText(headline);
  budget("preview-visible", Date.now() - started, 3000); // SC-006
  await expect(page.getByTestId("preview-banner")).toHaveText(en.cms.preview.banner);
  await expect(page.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
  expect(response?.headers()["cache-control"]).toMatch(/no-store/);

  await page.goto("/");
  await expect(page.locator('[data-block="hero"] h1')).not.toHaveText(headline);
});

test("a Hindi draft previews in Hindi", async ({ page }) => {
  const token = draftToken("hi", "प्रीव्यू शीर्षक");
  await page.goto(`/hi/cms-preview?content_type=cms.homepage&token=${encodeURIComponent(token)}`);
  await expect(page.locator("html")).toHaveAttribute("lang", "hi");
  await expect(page.locator('[data-block="hero"] h1')).toHaveText("प्रीव्यू शीर्षक");
  await expect(page.getByTestId("preview-banner")).toHaveText(hi.cms.preview.banner);
});

test("an invalid or missing token shows 'preview expired'", async ({ page }) => {
  await page.goto("/cms-preview?content_type=cms.homepage&token=forged:token");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(en.cms.preview.expiredTitle);
  await page.goto("/cms-preview");
  await expect(page.getByTestId("preview-expired")).toBeVisible();
});
