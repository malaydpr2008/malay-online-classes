// Slice 016a (research R7, contracts/review.md § Screenshot matrix): screenshots of one page group for the Owner's
// review. Not part of the E2E suite: `just ui-shots <group>` runs it with playwright.shots.config.ts against the
// CI-like production stack. Output: .verify/ui-shots/<group>/<route>.<lang>.<theme>.<width>.png + index.html.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { test, type Page } from "@playwright/test";
import en from "../../messages/en.json" with { type: "json" };
import hi from "../../messages/hi.json" with { type: "json" };
import { signUpAndVerify } from "../helpers/account";
import { GROUPS, localized, routesFor, slug, type Group, type Route } from "../helpers/routes";

const group = (process.env.UI_SHOTS_GROUP ?? "preview") as Group;
if (!GROUPS.includes(group)) throw new Error(`Unknown group ${group}; one of ${GROUPS.join(", ")}`);
const OUT = join(fileURLToPath(new URL("../../../../.verify/ui-shots", import.meta.url)), group);
const WIDTHS = [360, 1280] as const;
const LOCALES = ["en", "hi"] as const;
const THEMES = ["light", "dark"] as const;

test.describe.configure({ mode: "serial" });

const shots: { route: string; file: string; lang: string; theme: string; width: number }[] = [];

async function prepare(page: Page, route: Route, width: number, lang: "en" | "hi") {
  const m = lang === "en" ? en : hi;
  switch (route.prepare) {
    case "menu":
      if (width < 768) await page.getByRole("button", { name: m.common.menu, exact: true }).click();
      break;
    case "accountMenu":
      await page.getByRole("button", { name: m.common.accountMenu }).first().click();
      break;
    case "search":
      await page.locator("[data-search-trigger]").first().click();
      // wait for the dialog's own field (its chunk loads on first use), then type into it
      await page.getByRole("combobox").last().waitFor();
      await page.getByRole("combobox").last().fill("algebra");
      await page.waitForTimeout(1200);
      break;
    default:
      break;
  }
}

test(`ui shots: ${group}`, async ({ browser, baseURL }) => {
  test.setTimeout(30 * 60_000);
  mkdirSync(OUT, { recursive: true });
  // UI_SHOTS_ONLY=/dev/ui retakes one route of the group
  const routes = routesFor(group).filter((r) => !process.env.UI_SHOTS_ONLY || r.path === process.env.UI_SHOTS_ONLY);
  let learnerState: Awaited<ReturnType<Awaited<ReturnType<typeof browser.newContext>>["storageState"]>> | undefined;

  for (const route of routes) {
    for (const width of WIDTHS) {
      for (const lang of LOCALES) {
        for (const theme of THEMES) {
          const needsAccount = route.needs === "learner" || route.needs === "newAccount";
          const context = await browser.newContext({
            baseURL,
            viewport: { width, height: 800 },
            reducedMotion: "reduce",
            storageState: route.needs === "learner" ? learnerState : undefined,
          });
          await context.addInitScript((value) => localStorage.setItem("theme", value), theme);
          const page = await context.newPage();
          page.setDefaultTimeout(30_000); // a missing control fails fast instead of hanging the run
          if (needsAccount && (route.needs === "newAccount" || !learnerState)) {
            await signUpAndVerify(page, "shots");
            if (route.needs === "learner") learnerState = await context.storageState();
          }
          if (route.prepare === "slowNetwork") {
            await page.route("**/api/**", async (r) => {
              await new Promise((resolve) => setTimeout(resolve, 4000));
              await r.continue();
            });
          }
          await page.goto(localized(route.path, lang));
          await page.locator("html[data-hydrated]").waitFor({ state: "attached", timeout: 45_000 });
          await page.waitForLoadState("networkidle").catch(() => null);
          await prepare(page, route, width, lang);
          const file = `${slug(route)}.${lang}.${theme}.${width}.png`;
          await page.screenshot({
            path: join(OUT, file),
            fullPage: route.prepare === undefined,
            animations: "disabled",
          });
          shots.push({ route: slug(route), file, lang, theme, width });
          await context.close();
        }
      }
    }
  }

  const byRoute = Map.groupBy(shots, (shot) => shot.route);
  const sections = [...byRoute]
    .map(
      ([route, list]) =>
        `<section><h2>${route}</h2><div class="row">${list
          .map(
            (s) =>
              `<figure><a href="${s.file}"><img loading="lazy" src="${s.file}" alt=""></a><figcaption>${s.lang} · ${s.theme} · ${s.width}px</figcaption></figure>`,
          )
          .join("")}</div></section>`,
    )
    .join("\n");
  writeFileSync(
    join(OUT, "index.html"),
    `<!doctype html><meta charset="utf-8"><title>UI shots: ${group}</title><style>body{font:14px system-ui;margin:24px}` +
      `.row{display:flex;gap:16px;overflow-x:auto;align-items:flex-start}figure{margin:0}img{width:240px;border:1px solid #ccc}` +
      `</style><h1>UI shots: ${group}</h1>${sections}`,
  );
});
