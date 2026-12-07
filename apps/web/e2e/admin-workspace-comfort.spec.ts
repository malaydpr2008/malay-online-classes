// Slice 018c in the browser: dashboard quick actions per role (US4), a new page from the About
// template (US1, SC-001 timed) and the Hindi to update list (US3). The rules themselves are tested in
// apps/api (workspace/tests/test_quick_actions.py, test_hindi.py, cms/tests/test_starters.py).
import { staffWithTwoFactor } from "./helpers/staff";
import { expect, test } from "./helpers/test";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

const ALL = [
  "New article (English)",
  "New article (Hindi)",
  "New page",
  "New course",
  "Upload video",
  "Add YouTube video",
];

test("an Admin starts a page from the About template from a quick action", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin");
  const actions = page.getByRole("navigation", { name: "Quick actions" });
  for (const label of ALL) await expect(actions.getByRole("link", { name: label })).toBeVisible();

  const started = Date.now();
  await actions.getByRole("link", { name: "New page" }).click();
  await expect(page).toHaveURL(/\/cms-admin\/pages\/add\/cms\/standardpage\/\d+\/$/);
  await page.locator("#id_title").fill(`About template ${started}`);
  await page.locator("#id_start_from").selectOption("about");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page).toHaveURL(/\/cms-admin\/pages\/\d+\/edit\/$/);
  const seconds = (Date.now() - started) / 1000;
  test.info().annotations.push({ type: "SC-001 seconds", description: seconds.toFixed(1) });
  expect(seconds).toBeLessThan(60);
  // the template filled the body: its headings are in the editor's fields. Wagtail's script moves the
  // saved blocks into inputs, whose values page.content() does not serialise, so read the values.
  const values = await page
    .locator("input, textarea")
    .evaluateAll((fields) => fields.map((field) => (field as HTMLInputElement).value).join("\n"));
  expect(values).toContain("Meet the teachers");
  expect(values).toContain("What learners say");
  await expect(page.locator("#id_start_from")).toHaveCount(0); // templates only when creating
});

test("a Writer sees only the article quick actions", async ({ page }) => {
  await staffWithTwoFactor(page, "Writer");
  const actions = page.getByRole("navigation", { name: "Quick actions" });
  await expect(actions.getByRole("link", { name: "New article (English)" })).toBeVisible();
  await expect(actions.getByRole("link", { name: "New article (Hindi)" })).toBeVisible();
  for (const label of ALL.slice(2)) await expect(actions.getByRole("link", { name: label })).toHaveCount(0);
});

test("the Hindi to update list opens from the Reports menu for an Admin", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin", "/cms-admin/reports/hindi/");
  await expect(page.getByRole("heading", { name: "Hindi to update" })).toBeVisible();
  // the seeds publish without a person, so the CI stack usually has nothing waiting
  await expect(page.getByTestId("hindi-empty").or(page.getByTestId("hindi-table"))).toBeVisible();
});
