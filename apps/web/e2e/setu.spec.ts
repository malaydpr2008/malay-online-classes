// Slice 024 · Vidya Setu: an institute applies, the owner approves it, its head signs in with a code from Telegram and
// brings people in with a link. The only spec that turns "Who may open an institute", so it is one test.
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { PNG_1PX, ready, signUpAndVerify } from "./helpers/account";
import { slow } from "./helpers/gate";
import { staffWithTwoFactor } from "./helpers/staff";
import { newChat, say, sentTo } from "./helpers/telegram";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");
test.use({ actionTimeout: slow(30_000) }); // one long test: say early where it stops

const t = en.setu;

async function accessible(page: Page, where: string) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations, where).toEqual([]);
}

/** The owner's way to the page: the menu, never an address. */
async function openVidyaSetu(page: Page) {
  await page.goto("/cms-admin/");
  await page
    .getByRole("link", { name: /^Vidya Setu/ })
    .first()
    .click();
  await expect(page.getByTestId("setu-who")).toBeVisible();
}

async function whoMayOpen(page: Page, who: "Only our own staff" | "Every member of the website") {
  await openVidyaSetu(page);
  await page.getByTestId("setu-who").getByLabel(who).check();
  await page.getByTestId("setu-who").getByRole("button", { name: "Save" }).click();
  await expect(page.getByTestId("setu-who").getByLabel(who)).toBeChecked();
}

/** The newest code the bot sent to this chat. */
const codeIn = (chat: number) =>
  sentTo(chat)
    .map((text) => /^(\d{6}) is your code/.exec(text)?.[1])
    .filter(Boolean)
    .at(-1);

test("what Vidya Setu is, in both languages", async ({ page }) => {
  for (const [path, words] of [
    ["/vidya-setu", en.setuAbout],
    ["/hi/vidya-setu", hi.setuAbout],
  ] as const) {
    await ready(page, path);
    await expect(page.getByRole("heading", { level: 1, name: words.title })).toBeVisible();
    await accessible(page, path);
  }
});

test("a signed-out person is asked to sign in and keeps the invitation", async ({ page }) => {
  await ready(page, "/setu/invite/not-a-real-link");
  await expect(page).toHaveURL(/\/auth\/login\?next=%2Fsetu%2Finvite%2Fnot-a-real-link/);
});

test("an institute from the application to its first colleague", async ({ page: owner, browser }) => {
  test.setTimeout(slow(300_000));
  const institute = `Setu Classes ${Date.now() % 1_000_000}`;
  const chat = newChat();

  await staffWithTwoFactor(owner, "Super Admin");
  await whoMayOpen(owner, "Every member of the website");
  const headContext = await browser.newContext();
  const colleagueContext = await browser.newContext();
  try {
    // ── the application, Telegram first ──
    const head = await headContext.newPage();
    await signUpAndVerify(head, "setu-head", "Asha Head");
    await ready(head, "/me");
    await head.getByRole("link", { name: en.me.setu.cardOpen }).click();
    await head.getByRole("link", { name: t.home.apply }).click();
    await expect(head.getByText(t.apply.telegramBody)).toBeVisible();
    await head.getByRole("checkbox", { name: en.me.telegram.consent }).check();
    const bot = new URL((await head.locator("[data-telegram-open]").getAttribute("href"))!);
    await say(head, chat, `/start ${bot.searchParams.get("start")}`);
    await head.getByRole("button", { name: t.apply.continue }).click();

    const form = head.getByRole("form", { name: t.apply.title });
    await form.getByRole("button", { name: t.apply.send }).click();
    await expect(form.getByRole("alert")).toContainText(t.errors.required);
    await accessible(head, "the application with errors");
    await form.getByLabel(t.fields.name).fill(institute);
    await form.getByLabel(t.fields.city).fill("Pratapgarh");
    await form.getByLabel(t.fields.address).fill("12 Station Road");
    await form.getByLabel(t.fields.phone).fill("98765 43210");
    await form.getByLabel(t.fields.teaches).fill("Maths and science, classes 9 to 12");
    await form.getByLabel(t.fields.paper).setInputFiles({ name: "sign.png", mimeType: "image/png", buffer: PNG_1PX });
    await form.getByRole("button", { name: t.apply.send }).click();
    await expect(head.getByRole("heading", { name: t.apply.sentTitle })).toBeVisible();
    await head.getByRole("link", { name: t.apply.back }).click();
    await expect(head.getByTestId("setu-places")).toContainText(t.status.waiting);

    // ── the owner reads it and approves ──
    await openVidyaSetu(owner);
    await owner
      .getByTestId("setu-waiting")
      .getByRole("row", { name: institute })
      .getByRole("link", { name: /^Look at it/ })
      .click();
    await expect(owner.getByTestId("setu-applicant")).toContainText("Asha Head");
    const paper = await owner.request.get(
      (await owner.getByRole("link", { name: /See the paper/ }).getAttribute("href"))!,
    );
    expect(paper.headers()["content-type"]).toContain("image/jpeg");
    await owner.locator("summary", { hasText: "Approve" }).click();
    await owner.getByRole("button", { name: `Yes, approve ${institute}` }).click();
    await expect(owner.getByTestId("setu-state")).toHaveText("Open");
    await expect.poll(() => sentTo(chat).some((text) => text.includes(`${institute} is approved`))).toBe(true);

    // ── the head's code ──
    await ready(head, "/setu");
    await head.getByRole("link", { name: `Open ${institute}` }).click();
    await head.getByRole("button", { name: t.gate.send, exact: true }).click();
    await expect.poll(() => codeIn(chat)).toBeTruthy();
    const code = codeIn(chat)!;
    await head.getByLabel(t.gate.code).fill(code === "000000" ? "111111" : "000000");
    await head.getByRole("button", { name: t.gate.check }).click();
    await expect(head.getByTestId("setu-institute").getByRole("alert")).toContainText(t.gate.wrong);
    await accessible(head, "the code");
    await head.getByLabel(t.gate.code).fill(code);
    await head.getByRole("button", { name: t.gate.check }).click();
    await expect(head.getByRole("heading", { name: t.overview.title })).toBeVisible();
    const inside = new URL(head.url()).pathname;

    // ── a colleague comes in with a link ──
    const nav = head.getByRole("navigation", { name: t.shell.nav.label });
    await nav.getByRole("link", { name: t.shell.nav.people }).click();
    await head.getByLabel(t.people.inviteName).fill("Ravi");
    await head.getByRole("checkbox", { name: t.roles.front_desk }).check();
    await head.getByRole("button", { name: t.people.inviteMake }).click();
    const link = new URL(await head.getByLabel(t.people.link, { exact: true }).inputValue());
    expect(link.pathname).toMatch(/^\/setu\/invite\/.{20,}/);
    await expect(head.getByTestId("setu-invites")).toContainText("Ravi");
    await accessible(head, "people");

    const colleague = await colleagueContext.newPage();
    await signUpAndVerify(colleague, "setu-desk", "Ravi Desk");
    await ready(colleague, link.pathname);
    await expect(colleague.getByTestId("setu-invitation")).toContainText(institute);
    await accessible(colleague, "the invitation");
    await colleague.getByRole("button", { name: t.invite.accept }).click();
    await expect(colleague.getByTestId("setu-institute")).toContainText(t.roles.front_desk); // no code: not a head
    await expect(colleague.getByRole("link", { name: t.shell.nav.records })).toHaveCount(0);
    await ready(colleague, `${inside}/details`);
    await expect(colleague.getByText("12 Station Road")).toBeVisible();
    await expect(colleague.getByRole("button", { name: t.details.save })).toHaveCount(0);
    await ready(colleague, link.pathname); // the link worked once
    await expect(colleague.getByText(t.invite.gone)).toBeVisible();

    // ── roles, details, records ──
    await ready(head, `${inside}/people`);
    await head.getByRole("button", { name: "Change the roles of Ravi Desk" }).click();
    const ravi = head.getByTestId("setu-people").getByRole("listitem").filter({ hasText: "Ravi Desk" });
    await ravi.getByRole("checkbox", { name: t.roles.teacher }).check();
    await ravi.getByRole("button", { name: t.people.save }).click();
    await expect(ravi).toContainText(`${t.roles.front_desk}, ${t.roles.teacher}`);
    await head.getByRole("button", { name: t.people.leave }).click();
    await head.getByRole("button", { name: t.people.leaveYes }).click();
    await expect(head.getByTestId("setu-institute").getByRole("alert")).toContainText(t.errors.last_head);

    await nav.getByRole("link", { name: t.shell.nav.details }).click();
    await head.getByLabel(t.fields.city).fill("Udaipur");
    await head.getByRole("button", { name: t.details.save }).click();
    await expect(head.getByText(t.saved)).toBeVisible();
    await accessible(head, "details");
    await nav.getByRole("link", { name: t.shell.nav.records }).click();
    await expect(head.getByTestId("setu-records")).toContainText("Ravi Desk joined");
    await accessible(head, "records");
    await ready(head, `/hi${inside}/records`);
    await expect(head.getByRole("heading", { name: hi.setu.records.title })).toBeVisible();
    await accessible(head, "records in Hindi");

    // ── and out again ──
    await ready(head, `${inside}/people`);
    await head.getByRole("button", { name: "Remove Ravi Desk" }).click();
    await head.getByRole("button", { name: t.people.removeYes }).click();
    await expect(head.getByText("Ravi Desk was removed.")).toBeVisible();
    await ready(colleague, inside);
    await expect(colleague.getByText(t.shell.missing)).toBeVisible();
  } finally {
    await whoMayOpen(owner, "Only our own staff");
    await headContext.close();
    await colleagueContext.close();
  }
});
