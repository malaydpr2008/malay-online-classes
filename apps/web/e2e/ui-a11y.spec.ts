// Slice 016a (SC-007, research R8): every public route of the refresh, in English and Hindi, light and dark, has
// no axe violations (WCAG 2.2 AA tags), and no kit text (buttons, badges, labels) is clipped in Hindi.
// Routes come from e2e/helpers/routes.ts (shared with `just ui-shots`). Views that need an interaction (menus,
// dialogs, throttled loading) are covered by their own specs; the preview pages by ui-preview / cms-blocks.
import AxeBuilder from "@axe-core/playwright";
import type { BrowserContext, Page } from "@playwright/test";
import { signUpAndVerify } from "./helpers/account";
import { ALL_ROUTES, localized, slug } from "./helpers/routes";
import { expect, test } from "./helpers/test";

test.skip(({ browserName }) => browserName === "webkit", "the sweep runs once (desktop Chromium)");

const ROUTES = ALL_ROUTES.filter((route) => route.group !== "preview" && !route.prepare);

let learner: Awaited<ReturnType<BrowserContext["storageState"]>> | undefined;

async function clippedKitText(page: Page): Promise<string[]> {
  return page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>(".ui-button, [data-ui=badge], [data-ui=label]")]
      .filter((el) => el.offsetParent !== null && el.scrollWidth > el.clientWidth + 1)
      .map((el) => `${el.tagName.toLowerCase()} "${el.textContent?.trim().slice(0, 40)}"`),
  );
}

for (const route of ROUTES) {
  for (const locale of ["en", "hi"] as const) {
    for (const theme of ["light", "dark"] as const) {
      test(`${slug(route)} (${locale}, ${theme})`, async ({ browser, baseURL }) => {
        test.setTimeout(120_000);
        if (route.needs === "learner" && !learner) {
          const setup = await browser.newContext({ baseURL });
          await signUpAndVerify(await setup.newPage(), "a11y");
          learner = await setup.storageState();
          await setup.close();
        }
        const context = await browser.newContext({
          baseURL,
          colorScheme: theme,
          storageState: route.needs === "learner" ? learner : undefined,
        });
        const page = await context.newPage();
        if (route.needs === "newAccount") await signUpAndVerify(page, "a11y-new");
        await page.goto(localized(route.path, locale));
        await page.locator("html[data-hydrated]").waitFor({ state: "attached" });
        await page.waitForLoadState("networkidle").catch(() => null);

        const results = await new AxeBuilder({ page })
          .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
          // third-party frames (YouTube) are not ours to fix
          .exclude("iframe")
          .analyze();
        expect(results.violations.map((v) => [v.id, v.nodes.slice(0, 3).map((n) => n.target)])).toEqual([]);
        if (locale === "hi") expect(await clippedKitText(page)).toEqual([]);
        await context.close();
      });
    }
  }
}

// Windows high contrast / forced colours (spec Edge Cases): fields keep a visible edge and focus stays visible.
test("forced colours: fields keep their border and focus stays visible", async ({ page }) => {
  await page.emulateMedia({ forcedColors: "active" });
  await page.goto("/auth/login");
  const field = page.locator("input[data-ui=control]").first();
  await field.focus();
  const style = await field.evaluate((el) => {
    const s = getComputedStyle(el);
    return { border: parseFloat(s.borderTopWidth), outline: s.outlineStyle, outlineWidth: parseFloat(s.outlineWidth) };
  });
  expect(style.border).toBeGreaterThan(0);
  expect(style.outline).not.toBe("none");
  expect(style.outlineWidth).toBeGreaterThan(0);
});
