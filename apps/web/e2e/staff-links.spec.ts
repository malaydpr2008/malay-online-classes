// Slice 018b US1: staff reach the admin from the website. The avatar menu offers "Admin workspace" and pages
// they may edit show "Edit this page"; visitors and Learners see neither and never ask the API (SC-002).
// Who may edit what is covered by the API tests (apps/api/accounts/tests/test_edit_link.py).
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { signUpAndVerify } from "./helpers/account";
import { localized, routesFor, type Group } from "./helpers/routes";
import { staffWithTwoFactor } from "./helpers/staff";
import { expect, test, type Page } from "./helpers/test";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

const pill = (page: Page) => page.locator("[data-staff-edit]");

/** One public page of each route group a Learner can open (what SC-002 sweeps). */
const SWEEP_GROUPS: Group[] = ["home-shell", "learning", "engage", "institute", "blog"];
const sweep = SWEEP_GROUPS.flatMap((group) =>
  routesFor(group)
    .filter((route) => route.needs === "none" && !route.prepare)
    .slice(0, 2)
    .map((route) => route.path),
);

async function noStaffLinks(page: Page) {
  const asked: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/edit-link/")) asked.push(request.url());
  });
  for (const path of sweep) {
    for (const locale of ["en", "hi"] as const) {
      await page.goto(localized(path, locale));
      // the staff check runs once the session is known: wait for it (a signed-in page never goes network-idle)
      await page.waitForFunction(() => "mocSession" in window);
      await page.evaluate(() => (window as unknown as { mocSession: Promise<unknown> }).mocSession);
      await page.waitForTimeout(300);
      await expect(pill(page), path).toBeHidden();
      await expect(page.locator("#account-menu [data-staff-link]"), path).toHaveCount(0);
    }
  }
  expect(asked).toEqual([]);
}

test("an Admin opens the workspace and a page's editor from the website, in either language", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin");

  await page.goto("/courses/algebra-basics");
  await page.getByRole("button", { name: en.common.accountMenu }).click();
  const workspace = page.getByRole("link", { name: en.staff.adminWorkspace });
  await expect(workspace).toHaveAttribute("href", "/cms-admin/");

  const edit = page.getByRole("link", { name: en.staff.editThisPage });
  await expect(edit).toBeVisible();
  await expect(edit).toHaveAttribute("href", /^\/cms-admin\/pages\/\d+\/edit\/$/);
  await edit.click();
  await expect(page).toHaveURL(/\/cms-admin\/pages\/\d+\/edit\/$/);
  await expect(page.locator("#id_title")).toHaveValue(/Algebra/i);

  await page.goto("/hi/courses");
  await expect(page.getByRole("link", { name: hi.staff.editThisPage })).toBeVisible();

  // phone width: the pill (bottom left) stays clear of the institute's WhatsApp button (bottom right)
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/institute");
  await expect(edit).toBeVisible();
  const whatsapp = page.locator('[data-ui="institute-whatsapp"]');
  await expect(whatsapp).toBeVisible();
  const a = (await edit.boundingBox())!;
  const b = (await whatsapp.boundingBox())!;
  const overlaps = a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
  expect(overlaps).toBe(false);
});

test("a Writer gets the workspace link but no edit link on a course they may not edit", async ({ page }) => {
  await staffWithTwoFactor(page, "Writer");
  const answered = page.waitForResponse((response) => response.url().includes("/edit-link/"));
  await page.goto("/courses/algebra-basics");
  expect((await answered).status()).toBe(404);
  await expect(pill(page)).toBeHidden();
  await page.getByRole("button", { name: en.common.accountMenu }).click();
  await expect(page.getByRole("link", { name: en.staff.adminWorkspace })).toBeVisible();
});

// the sweeps open 20 pages each
test("a visitor sees no staff links and asks nothing", async ({ page }) => {
  test.slow();
  await noStaffLinks(page);
});

test("a Learner sees no staff links and asks nothing", async ({ page }) => {
  test.slow();
  await signUpAndVerify(page, "staff-links");
  await noStaffLinks(page);
  // the bare "/" follows the language last read (the sweep ends in Hindi), so match either label
  await page.goto("/");
  const menu = page.getByRole("button", { name: en.common.accountMenu });
  await menu.or(page.getByRole("button", { name: hi.common.accountMenu })).click();
  const workspace = page.getByRole("link", { name: en.staff.adminWorkspace });
  await expect(workspace.or(page.getByRole("link", { name: hi.staff.adminWorkspace }))).toHaveCount(0);
});
