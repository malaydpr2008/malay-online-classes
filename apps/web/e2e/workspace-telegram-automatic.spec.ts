// Slice 023 · Telegram → Automatic posts: a new article makes a draft, staff find it on the dashboard and send it,
// and the group gets it in its own language. Needs the compose.ci.yml stack (fake Telegram, no beat).
import { expect, test } from "./helpers/test";
import { manage } from "./helpers/account";
import { slow } from "./helpers/gate";
import { callsTo } from "./helpers/telegram";
import { adminWithGroup, fromMenu, noAxeProblems, save, write } from "./helpers/telegram-staff";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

/** A copy of the sample article, published in English and Hindi. */
function publishArticle(title: string, slug: string, hindi: string) {
  const lines = [
    "from wagtail.models import Locale",
    "from blog.models import ArticlePage",
    "sample = ArticlePage.objects.live().filter(locale__language_code='en').order_by('pk').first()",
    `new = {'title': '${title}', 'draft_title': '${title}', 'slug': '${slug}'}`,
    "page = sample.copy(update_attrs=new, copy_revisions=False, keep_live=False)",
    "page.save_revision().publish()",
    "other = page.copy_for_translation(Locale.objects.get(language_code='hi'), copy_parents=True)",
    `other.title = '${hindi}'`,
    "other.save_revision().publish()",
  ];
  manage("shell", "-c", lines.join("\n"));
}

test("a new article becomes a draft, which an Admin sends to a group in Hindi", async ({ page }) => {
  test.setTimeout(slow(180_000));
  const { group, title } = await adminWithGroup(page);

  await fromMenu(page, "Automatic posts");
  const articles = page.locator('[data-kind="article"]');
  await expect(articles.getByRole("radio", { name: "Make a draft, I press send" })).toBeChecked();
  await noAxeProblems(page);
  // only this test's group: others run beside it
  for (const box of await articles.getByRole("checkbox").all()) await box.uncheck();
  await articles.getByRole("checkbox", { name: title }).check();
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText("Saved.", { exact: true })).toBeVisible();
  await page.getByRole("combobox", { name: title }).selectOption("hi");
  await page.getByRole("button", { name: "Save the languages" }).click();
  await expect(page.getByRole("combobox", { name: title })).toHaveValue("hi");
  await expect(articles.getByRole("checkbox", { name: title })).toBeChecked();

  const number = Math.abs(group);
  const [english, hindi] = [`Fractions ${number}`, `भिन्न ${number}`];
  publishArticle(english, `fractions-${number}`, hindi);
  manage("telegram_fake", "look");

  await page.goto("/cms-admin/");
  await expect(page.getByRole("link", { name: /Automatic Telegram posts to check/ })).toBeVisible();
  await fromMenu(page, "Automatic posts");
  await page.getByRole("link", { name: /^Check the waiting drafts/ }).click();
  const draft = page.getByRole("link", { name: new RegExp(`^Send or schedule.*${english}`) });
  await expect(draft).toBeVisible();
  await draft.click();
  await expect(page.getByTestId("post-why")).toContainText("a new article is on the website");
  await expect(page.getByTestId("post-preview")).toContainText(english);
  await expect(page.getByTestId("post-preview-hi")).toContainText(hindi);
  await expect(page.getByTestId("post-targets")).toContainText(`${title} (Hindi)`);
  for (const id of ["post-preview", "post-preview-hi"]) {
    const card = page.getByTestId(id).locator("img");
    await expect.poll(() => card.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(1200);
  }
  await noAxeProblems(page);
  expect(callsTo(group).filter(({ method }) => method.startsWith("send"))).toEqual([]); // a draft waits

  await page.getByRole("link", { name: "Change" }).click();
  await write(page, `${hindi} पढ़ें`, "body_hi");
  await save(page);
  await expect(page.getByTestId("post-preview-hi")).toContainText(`${hindi} पढ़ें`);

  await page.getByText(/^Send it now to 1 chat$/).click();
  await page.getByRole("button", { name: "Yes, send it now" }).click();
  await expect(page.getByTestId("post-status")).toHaveText("Sent", { timeout: slow(20_000) });
  const call = callsTo(group).at(-1)!;
  expect(call.method).toBe("sendPhoto");
  expect(call.params.caption).toContain(`${hindi} पढ़ें`);
  const button = call.params.reply_markup?.inline_keyboard?.flat()[0];
  expect(button?.text).toBe("लेख पढ़ें");
  expect(button?.url).toContain("/hi/blog/");
  await noAxeProblems(page);

  // the blog's own specs count on the sample articles
  const gone = `[p.unpublish() for p in ArticlePage.objects.filter(slug__startswith='fractions-${number}')]`;
  manage("shell", "-c", `from blog.models import ArticlePage\n${gone}`);
});
