// Slice 016a US1 (FR-009): the design system preview shows every section in both languages and themes with no
// accessibility violations. Needs a build with NEXT_PUBLIC_DEV_ROUTES=true (the compose.ci.yml stack); the
// production gate (not found) is unit-tested in tests/unit/ui-preview-gate.test.tsx.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };

test.skip(({ browserName }) => browserName === "webkit", "preview checks run once (desktop Chromium)");

const SECTIONS = 21;

for (const [path, messages] of [
  ["/dev/ui", en],
  ["/hi/dev/ui", hi],
] as const) {
  for (const theme of ["light", "dark"] as const) {
    test(`${path} (${theme}): every section, no accessibility violations`, async ({ page }) => {
      test.setTimeout(120_000);
      await page.emulateMedia({ colorScheme: theme });
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1, name: messages.devUi.title })).toBeVisible();
      await expect(page.locator("section[aria-labelledby^='ui-'][aria-labelledby$='-title']")).toHaveCount(SECTIONS);
      await expect(page.getByRole("heading", { level: 2, name: messages.devUi.illustrations })).toBeVisible();
      if (theme === "dark") await expect(page.locator("html")).toHaveClass(/dark/);
      const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
      expect(results.violations.map((v) => [v.id, v.nodes.slice(0, 3).map((n) => n.target)])).toEqual([]);
    });
  }
}

test("the invoker button and the popover open without page script", async ({ page }) => {
  await page.goto("/dev/ui");
  await page.getByRole("button", { name: en.devUi.sample.openMenu }).click();
  await expect(page.locator("#ui-popover")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.locator("#ui-popover")).toBeHidden();
});
