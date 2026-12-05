// Slice 018 US2: a Writer starts an article from a template, saves a draft, can only submit (not
// publish), and submission waits for the required facts. Approval is covered by the API tests
// (apps/api/blog/tests/test_workflow.py); this is the Writer's side of the admin.
import { expect, test } from "./helpers/test";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

test("a Writer drafts from a template and can submit but not publish", async ({ page }) => {
  await staffWithTwoFactor(page, "Writer", "/cms-admin/");
  const sidebar = page.getByRole("navigation", { name: "Main menu" });
  await expect(sidebar.getByRole("link", { name: "Users" })).toHaveCount(0);
  await expect(sidebar.getByRole("button", { name: "Settings", exact: true })).toHaveCount(0);

  await page.goto("/cms-admin/blog/new/en/");
  await expect(page).toHaveURL(/\/cms-admin\/pages\/add\/blog\/articlepage\/\d+\/$/);
  const title = `Writer draft ${Date.now()}`;
  await page.locator("#id_title").fill(title);
  await page.locator("#id_start_from").selectOption("tutorial");

  // a draft needs only a title
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page).toHaveURL(/\/cms-admin\/pages\/\d+\/edit\/$/);
  // the template filled the body (rich text keeps its text in the editor's value attribute)
  expect(await page.content()).toContain("Start with one or two sentences");
  await expect(page.locator("#id_start_from")).toHaveCount(0); // templates only when creating

  // no Publish action for a Writer; submitting without the article's facts is refused
  await expect(page.getByRole("button", { name: "Publish" })).toHaveCount(0);
  await page.getByRole("button", { name: "More actions" }).click();
  await page.getByRole("button", { name: "Submit to Review before publishing" }).click();
  await expect(page.getByText(/could not be (saved|submitted)/i)).toBeVisible();
});
