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

async function send(page: Page, chat: number, message: Record<string, unknown>) {
  const response = await page.request.post("/api/v1/telegram/webhook/", {
    headers: { "X-Telegram-Bot-Api-Secret-Token": SECRET },
    data: {
      update_id: Math.floor(Math.random() * 2 ** 50),
      message: {
        chat: { id: chat, type: "private" },
        from: { id: chat, first_name: "Priya", is_bot: false, language_code: "en" },
        ...message,
      },
    },
  });
  expect(response.status(), "the webhook takes the update").toBe(200);
}

export const say = (page: Page, chat: number, text: string) => send(page, chat, { text });

/** The person taps "Share my phone number"; Telegram sends the number without "+". */
export const sharePhone = (page: Page, chat: number, stored: string) =>
  send(page, chat, { contact: { phone_number: stored.replace("+", ""), user_id: chat } });

/** Everything the bot sent to this chat, oldest first. */
export function sentTo(chat: number): string[] {
  const calls = JSON.parse(manage("telegram_fake", "sent", "--chat", String(chat))) as {
    params: { text?: string };
  }[];
  return calls.map((call) => call.params.text ?? "");
}

/** Tick, then press Start in Telegram with the link's code. */
export async function connect(page: Page, chat: number) {
  await ready(page, "/me/telegram");
  await page.getByRole("checkbox", { name: en.me.telegram.consent }).check();
  const href = await page.locator("[data-telegram-open]").getAttribute("href");
  await say(page, chat, `/start ${new URL(href!).searchParams.get("start")}`);
}
