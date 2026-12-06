// Slice 018b US3 (and US2 in the browser): the admin's block picker explains each block with a sentence and a
// picture, and an author and a category created in English can be chosen at once in a new Hindi article.
// Completeness (every block in every stream) is checked by apps/api/cms/tests/test_picker_help.py.
import { staffWithTwoFactor } from "./helpers/staff";
import { expect, test, type Page } from "./helpers/test";

test.skip(({ browserName }) => browserName === "webkit", "staff flows run once (desktop Chromium)");

async function pageId(page: Page, path: string): Promise<number> {
  const response = await page.request.get(`/api/v1/cms/pages/resolve/?path=${path}&locale=en`);
  expect(response.ok()).toBe(true);
  return (await response.json()).page_id;
}

/** Opens the first block picker of the editor and previews `label`: its sentence and its picture. */
async function expectHelp(page: Page, label: string) {
  await page.getByRole("button", { name: "Insert a block" }).first().click();
  const picker = page.locator(".w-combobox");
  await expect(picker).toBeVisible();
  await picker.locator(".w-combobox__field input").fill(label);
  await expect(picker.getByRole("option", { name: new RegExp(`^${label}`) }).first()).toBeVisible();
  // the preview button sits beside its option; the search leaves this block first
  await picker.getByRole("button", { name: "Preview" }).first().click();
  const preview = page.locator(".w-combobox-preview");
  await expect(preview.locator(".w-combobox-preview__description")).not.toBeEmpty();
  const picture = page.frameLocator(".w-combobox-preview__iframe").locator("img");
  await expect(picture).toHaveAttribute("src", /\/static\/cms\/block-previews\/[a-z_]+\.jpg$/);
  await expect.poll(() => picture.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);
  await page.keyboard.press("Escape");
}

test("the block picker explains blocks with words and a picture", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin");
  await page.goto(`/cms-admin/pages/${await pageId(page, "/about")}/edit/`);
  await expectHelp(page, "Hero");
  await expectHelp(page, "Section");

  await page.goto("/cms-admin/blog/new/en/");
  await expect(page).toHaveURL(/\/cms-admin\/pages\/add\/blog\/articlepage\/\d+\/$/);
  await expectHelp(page, "Callout");

  // the pictures are for the admin only: a public page never asks for them
  const asked: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/block-previews/")) asked.push(request.url());
  });
  await page.goto("/about");
  await page.waitForLoadState("networkidle");
  expect(asked).toEqual([]);
});

test("an author and a category made in English are offered in a new Hindi article", async ({ page }) => {
  await staffWithTwoFactor(page, "Admin");
  const stamp = Date.now();
  const author = `E2E Author ${stamp}`;
  const category = `E2E Category ${stamp}`;

  await page.goto("/cms-admin/snippets/blog/author/add/?locale=en");
  await page.locator("#id_name").fill(author);
  await page.getByRole("button", { name: /^Save/ }).first().click();
  await expect(page.getByText(/created/i).first()).toBeVisible();

  await page.goto("/cms-admin/snippets/blog/blogcategory/add/?locale=en");
  await page.locator("#id_name").fill(category);
  await page.getByRole("button", { name: /^Save/ }).first().click();
  await expect(page.getByText(/created/i).first()).toBeVisible();

  await page.goto("/cms-admin/blog/new/hi/");
  await expect(page).toHaveURL(/\/cms-admin\/pages\/add\/blog\/articlepage\/\d+\/$/);
  await page
    .getByRole("button", { name: /choose.*category/i })
    .first()
    .click();
  const chooser = page.getByRole("dialog");
  await expect(chooser.getByText(category)).toBeVisible();
  await chooser.getByRole("button", { name: /close/i }).first().click();
  await expect(chooser).toBeHidden();
  await page
    .getByRole("button", { name: /choose.*author/i })
    .first()
    .click();
  await expect(page.getByRole("dialog").getByText(author)).toBeVisible();
});
