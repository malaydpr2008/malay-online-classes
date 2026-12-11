// Plays Telegram against the compose.ci.yml stack (slice 020): updates go to the real webhook through the router
// with the CI-only secret (`config/settings/ci.py`); what the bot sent comes from the fake Telegram.
import { expect, type Page } from "@playwright/test";
import en from "../../messages/en.json" with { type: "json" };
import { manage, ready } from "./account";

const SECRET = "ci-only-telegram-webhook-secret";

/** A Telegram account nobody else in this run has. */
export const newChat = () => 1_000_000_000 + Math.floor(Math.random() * 1_000_000_000);

/** An Indian mobile number nobody else in this run has, as typed on the website and as stored. */
export function newPhone() {
  const digits = `9${String(Math.floor(Math.random() * 1e9)).padStart(9, "0")}`;
  return { typed: digits, stored: `+91${digits}` };
}

/** One update from Telegram, as it arrives at the website. */
async function update(page: Page, part: Record<string, unknown>): Promise<string> {
  const response = await page.request.post("/api/v1/telegram/webhook/", {
    headers: { "X-Telegram-Bot-Api-Secret-Token": SECRET },
    data: { update_id: Math.floor(Math.random() * 2 ** 50), ...part },
  });
  expect(response.status(), "the webhook takes the update").toBe(200);
  return response.text(); // for a tap: what Telegram shows the person
}

const send = (page: Page, chat: number, message: Record<string, unknown>) =>
  update(page, {
    message: {
      chat: { id: chat, type: "private" },
      from: { id: chat, first_name: "Priya", is_bot: false, language_code: "en" },
      ...message,
    },
  });

export const say = (page: Page, chat: number, text: string) => send(page, chat, { text });

/** The person taps "Share my phone number"; Telegram sends the number without "+". */
export const sharePhone = (page: Page, chat: number, stored: string) =>
  send(page, chat, { contact: { phone_number: stored.replace("+", ""), user_id: chat } });

/** Everything the bot asked Telegram to do in this chat, oldest first. */
export function callsTo(chat: number) {
  return JSON.parse(manage("telegram_fake", "sent", "--chat", String(chat))) as {
    method: string;
    params: {
      text?: string;
      caption?: string;
      user_id?: number;
      reply_markup?: { inline_keyboard?: { text: string; callback_data?: string; url?: string }[][] };
    };
  }[];
}

/** Everything the bot sent to this chat, oldest first. */
export const sentTo = (chat: number): string[] => callsTo(chat).map((call) => call.params.text ?? "");

// ── groups (slice 021) ───────────────────────────────────────────────────────────────────────

/** A group nobody else in this run has. */
export const newGroup = () => -newChat();

/** `by` makes the bot an admin of a new group with this title. */
export async function addBot(page: Page, group: number, title: string, by: number) {
  manage("telegram_fake", "group", title, "--chat", String(group)); // what Telegram answers when asked
  const rights = [
    "can_invite_users",
    "can_restrict_members",
    "can_delete_messages",
    "can_pin_messages",
    "can_manage_topics",
  ];
  await update(page, {
    my_chat_member: {
      chat: { id: group, type: "supergroup", title },
      from: { id: by },
      new_chat_member: { status: "administrator", ...Object.fromEntries(rights.map((right) => [right, true])) },
    },
  });
}

/** Somebody opens the group's link and asks to join. */
export const askToJoin = (page: Page, group: number, person: number) =>
  update(page, {
    chat_join_request: {
      chat: { id: group, type: "supergroup" },
      from: { id: person, first_name: "Priya", language_code: "en" },
      user_chat_id: person,
    },
  });

/** Tick, then press Start in Telegram with the link's code. */
export async function connect(page: Page, chat: number) {
  await ready(page, "/me/telegram");
  await page.getByRole("checkbox", { name: en.me.telegram.consent }).check();
  const href = await page.locator("[data-telegram-open]").getAttribute("href");
  await say(page, chat, `/start ${new URL(href!).searchParams.get("start")}`);
}

// ── events (slice 022) ───────────────────────────────────────────────────────────────────────

/** The words on the buttons under the last message here that has any. */
export function buttonsIn(chat: number) {
  const calls = callsTo(chat).filter((call) => call.params.reply_markup?.inline_keyboard?.length);
  return (calls.at(-1)?.params.reply_markup?.inline_keyboard ?? []).flat();
}

/** Somebody taps the button whose words start like this; what Telegram then shows them. */
export async function tap(page: Page, group: number, words: string, by: number): Promise<string> {
  // a notice below the announcement may have the link's button only
  const button = callsTo(group)
    .flatMap((call) => call.params.reply_markup?.inline_keyboard?.flat() ?? [])
    .filter(({ text }) => text.includes(words))
    .at(-1);
  expect(button?.callback_data, `a button “${words}”`).toBeTruthy();
  const answer = await update(page, {
    callback_query: {
      id: String(Math.floor(Math.random() * 1e9)),
      from: { id: by, first_name: "Priya", is_bot: false, language_code: "en" },
      data: button!.callback_data,
    },
  });
  return (JSON.parse(answer) as { text?: string }).text ?? "";
}

/** Somebody is in the group now, as Telegram tells the bot. */
export const comeIn = (page: Page, group: number, person: number) =>
  update(page, {
    chat_member: {
      chat: { id: group, type: "supergroup" },
      from: { id: person },
      new_chat_member: { status: "member", user: { id: person } },
    },
  });
