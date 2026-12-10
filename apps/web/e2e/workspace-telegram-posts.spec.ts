// Slice 021 · the Telegram menu of the staff workspace. US1: a post to a group, corrected and deleted. US2: the bot
// in a group. US3: a member and a stranger ask to join. Needs the compose.ci.yml stack (fake Telegram).
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import { grantRole, ready, signUpAndVerify } from "./helpers/account";
import { slow } from "./helpers/gate";
import { staffWithTwoFactor } from "./helpers/staff";
import { addBot, askToJoin, callsTo, connect, newChat, newGroup, sentTo } from "./helpers/telegram";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

const CHATS = "/cms-admin/telegram/chats/";
const t = en.me.telegram;

/** An Admin with their own Telegram connected, on Telegram → Chats, with our bot in a new group. */
async function adminWithGroup(page: Page) {
  const own = newChat();
  const group = newGroup();
  const title = `Class ${group}`;
  await staffWithTwoFactor(page, "Admin", CHATS);
  await expect(page.getByTestId("telegram-connect-first")).toBeVisible();
  await connect(page, own);
  await expect(page.getByText(t.phoneNotShared)).toBeVisible({ timeout: slow(10_000) });
  await addBot(page, group, title, own);
  await page.goto(CHATS);
  await page.getByTestId("telegram-chats").getByRole("link", { name: title }).click();
  await expect(page.getByTestId("chat-facts")).toContainText(title);
  return { own, group, title };
}

/** Writes into the form's text box; what was there goes. */
async function write(page: Page, text: string) {
  const box = page.locator('[data-contentpath="body"] [contenteditable="true"]');
  await box.click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type(text);
  // the editor hands its text to the form a quarter of a second after the last key
  await expect(page.locator('[name="body"]')).toHaveValue(new RegExp(text));
}

const save = (page: Page) =>
  page.getByRole("navigation", { name: "Actions (footer)" }).getByRole("button").first().click();

async function noAxeProblems(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .include(".workspace-page")
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  // soft: one run names every problem on every page
  expect.soft(violations.map((v) => `${v.id}: ${v.nodes.map((node) => node.html).join(" ")}`)).toEqual([]);
}

test("an Admin writes a post, looks at it, sends it to a group, corrects it and deletes it", async ({ page }) => {
  test.setTimeout(slow(180_000));
  const { own, group, title } = await adminWithGroup(page);
  await noAxeProblems(page);

  await page.goto("/cms-admin/snippets/telegram/post/add/");
  await page.getByRole("checkbox", { name: title }).check();
  await write(page, "New lesson today");
  await save(page);
  await expect(page.getByTestId("post-status")).toHaveText("Draft");
  await expect(page.getByTestId("post-preview")).toContainText("New lesson today");
  await expect(page.getByTestId("post-targets")).toContainText(title);
  expect(sentTo(group)).not.toContain("New lesson today"); // saving never sends

  // left without sending: the list opens it again
  await page.goto("/cms-admin/snippets/telegram/post/");
  await page
    .getByRole("link", { name: /^Send or schedule.*New lesson today/ })
    .first()
    .click();
  await expect(page.getByTestId("post-targets")).toContainText(title);
  await noAxeProblems(page);

  await page.getByRole("button", { name: "Send to me only" }).click();
  await expect.poll(() => sentTo(own)).toContain("New lesson today");
  expect(sentTo(group)).not.toContain("New lesson today");

  await page.getByText(/^Send it now to 1 chat$/).click();
  await page.getByRole("button", { name: "Yes, send it now" }).click();
  // the page reloads itself until every chat has its answer
  await expect(page.getByTestId("post-results").locator('[data-state="sent"]')).toContainText(title, {
    timeout: slow(20_000),
  });
  // a chat can have its answer a moment before the post does; until then the page still reloads
  await expect(page.getByTestId("post-status")).toHaveText("Sent", { timeout: slow(20_000) });
  expect(sentTo(group).filter((text) => text === "New lesson today")).toHaveLength(1);
  await noAxeProblems(page);

  await page.getByRole("link", { name: "Correct" }).click();
  await write(page, "New lesson at five");
  await save(page);
  await expect(page.getByTestId("post-preview")).toContainText("New lesson at five");
  await expect.poll(() => callsTo(group).at(-1)?.method).toBe("editMessageText");
  expect(sentTo(group).at(-1)).toBe("New lesson at five");

  await page.getByText("Delete it everywhere", { exact: true }).click();
  await page.getByRole("button", { name: "Yes, delete it everywhere" }).click();
  await expect.poll(() => callsTo(group).at(-1)?.method).toBe("deleteMessages");
  // the page looks again by itself
  await expect(page.getByTestId("post-status")).toHaveText("Deleted everywhere", { timeout: slow(20_000) });

  await page.getByRole("link", { name: "All posts" }).click();
  await expect(page).toHaveURL(/\/snippets\/telegram\/post\/$/);
});

test("a member joins from the website, a stranger is sent to register, the rest is for staff", async ({
  page,
  browser,
}) => {
  test.setTimeout(slow(180_000));
  const { group, title } = await adminWithGroup(page);
  const chatPage = page.url();
  await page.getByTestId("chat-joining").getByRole("radio", { name: "The bot approves" }).check();
  await page.getByTestId("chat-joining").getByRole("button", { name: "Save" }).click();
  await expect(page.getByTestId("chat-link")).toBeVisible();

  // a member (staff role: Telegram isn't open to all members in this run) finds it and gets in
  const context = await browser.newContext();
  const member = await context.newPage();
  const person = newChat();
  const name = `Joining ${Math.abs(group)}`;
  grantRole(await signUpAndVerify(member, "tg-join", name), "Content Editor");
  await connect(member, person);
  const row = member.locator("[data-telegram-groups]").getByRole("listitem").filter({ hasText: title });
  await expect(row.getByRole("link", { name: `${t.groups.join}: ${title}` })).toHaveAttribute(
    "href",
    /^https:\/\/t\.me\//,
    {
      timeout: slow(10_000),
    },
  );
  await askToJoin(member, group, person);
  await expect
    .poll(() => callsTo(group).at(-1))
    .toMatchObject({
      method: "approveChatJoinRequest",
      params: { user_id: person },
    });
  await ready(member, "/me/telegram");
  await expect(row.getByText(t.groups.in)).toBeVisible();

  const stranger = newChat();
  await askToJoin(member, group, stranger);
  await expect
    .poll(() => callsTo(group).at(-1))
    .toMatchObject({
      method: "declineChatJoinRequest",
      params: { user_id: stranger },
    });
  expect(sentTo(stranger)[0]).toContain("/auth/signup");

  // the group becomes one for class 9: this member didn't say their class, so staff decide
  await page.goto(chatPage);
  await expect(page.getByTestId("chat-people")).toContainText(name);
  await page.getByTestId("chat-people").getByRole("combobox").selectOption("remove");
  await page.getByTestId("chat-people").getByRole("button", { name: "Do it" }).click();
  await expect(page.getByTestId("chat-people")).toContainText("Removed");
  await page.getByTestId("chat-people").getByRole("button", { name: "Do it" }).click(); // Allow back
  await expect(page.getByTestId("chat-nobody")).toBeVisible();
  await page.getByText("Class / course / exam", { exact: true }).first().click();
  await page.getByRole("checkbox", { name: "Class 9", exact: true }).check();
  await page.getByTestId("chat-audience").getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("checkbox", { name: "Class 9", exact: true })).toBeChecked();

  await askToJoin(member, group, person);
  await page.goto("/cms-admin/telegram/requests/");
  const asked = page.getByTestId("join-requests").getByRole("row").filter({ hasText: title });
  await expect(asked).toContainText(name);
  await noAxeProblems(page);
  await asked.getByRole("button", { name: "Let in" }).click();
  await expect(asked).toHaveCount(0);
  expect(callsTo(group).at(-1)).toMatchObject({ method: "approveChatJoinRequest", params: { user_id: person } });
  await expect.poll(() => sentTo(person).at(-1)).toContain(title);
  await context.close();
});
