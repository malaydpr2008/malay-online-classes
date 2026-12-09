// Slice 020 · Telegram link. US1: connect and verify the phone. US2: stop, start, disconnect.
// Until an Admin opens it, Telegram is offered to staff only (owner D10), so these members get a staff role; the
// switch itself is workspace-telegram.spec.ts. Needs the compose.ci.yml stack (fake Telegram).
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import hi from "../messages/hi.json" with { type: "json" };
import { grantRole, ready, signUpAndVerify } from "./helpers/account";
import { slow } from "./helpers/gate";
import { connect, newChat, newPhone, say, sentTo, sharePhone } from "./helpers/telegram";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

const t = en.me.telegram;

async function offered(page: Page, tag: string) {
  grantRole(await signUpAndVerify(page, tag, "Priya Sharma"), "Content Editor");
}

async function savePhone(page: Page, typed: string) {
  await ready(page, "/me");
  await page.getByLabel(en.me.profile.phone).fill(typed);
  await page.getByRole("button", { name: en.me.profile.save }).click();
  await expect(page.getByText(en.me.profile.saved)).toBeVisible();
}

async function noAxeProblems(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(violations.map((v) => v.id)).toEqual([]);
}

test("connects from the card, verifies the phone, and the open page shows both by itself", async ({ page }) => {
  const chat = newChat();
  const phone = newPhone();
  await offered(page, "tg-connect");
  await savePhone(page, phone.typed);
  await page.locator("[data-telegram-card]").getByRole("link").click();
  await expect(page).toHaveURL(/\/me\/telegram$/);
  await expect(page.locator("[data-telegram-open]")).toHaveCount(0); // no link without the tick

  await page.getByRole("checkbox", { name: t.consent }).check();
  await expect(page.getByRole("img", { name: t.qrLabel })).toBeVisible();
  await noAxeProblems(page);
  await connect(page, chat);
  // SC-005: within 5 seconds of Start, without a reload
  await expect(page.getByText(t.connectedAs.replace("{name}", "Priya"))).toBeVisible({ timeout: slow(5_000) });
  await expect(page.getByText(t.phoneNotShared)).toBeVisible();
  await noAxeProblems(page);
  await expect.poll(() => sentTo(chat)[0] ?? "").toContain("Priya S.");
  expect(sentTo(chat)[0]).not.toContain("Sharma");

  await sharePhone(page, chat, phone.stored);
  await expect(page.getByText(t.phoneVerified)).toBeVisible({ timeout: slow(5_000) });
  await ready(page, "/me");
  await expect(page.locator("[data-phone-verified]")).toBeVisible();

  // another number is no longer the proven one
  await page.getByLabel(en.me.profile.phone).fill(newPhone().typed);
  await page.getByRole("button", { name: en.me.profile.save }).click();
  await expect(page.locator("[data-phone-verified]")).toHaveCount(0);

  await ready(page, "/me/privacy");
  await expect(page.getByText(/Updates on Telegram: agreed, in Telegram/)).toBeVisible();
});

test("a profile without a phone gets the shared one, and the banner goes", async ({ page }) => {
  const chat = newChat();
  const phone = newPhone();
  await offered(page, "tg-nophone");
  await connect(page, chat);
  await expect(page.getByText(t.phoneNotShared)).toBeVisible({ timeout: slow(10_000) });
  await sharePhone(page, chat, phone.stored);
  await expect(page.getByText(t.phoneVerified)).toBeVisible({ timeout: slow(10_000) });
  await ready(page, "/me");
  await expect(page.getByLabel(en.me.profile.phone)).toHaveValue(phone.stored);
  await page.waitForLoadState("load");
  await page.waitForTimeout(1_000); // the session answer arrives after load
  await expect(page.locator("[data-phone-card]")).toBeHidden();
});

test("a different number stays unverified and the website number stays; the page in Hindi", async ({ page }) => {
  const chat = newChat();
  const phone = newPhone();
  await offered(page, "tg-mismatch");
  await savePhone(page, phone.typed);
  await connect(page, chat);
  await expect(page.getByText(t.phoneNotShared)).toBeVisible({ timeout: slow(10_000) });
  await sharePhone(page, chat, newPhone().stored);
  await expect(page.getByText(t.phoneMismatch)).toBeVisible({ timeout: slow(10_000) });
  await ready(page, "/hi/me/telegram");
  await expect(page.getByText(hi.me.telegram.phoneMismatch)).toBeVisible();
  await noAxeProblems(page);
  await ready(page, "/me");
  await expect(page.getByLabel(en.me.profile.phone)).toHaveValue(phone.stored);
  await expect(page.locator("[data-phone-verified]")).toHaveCount(0);
});

test("stop and start on either side; disconnect and connect again", async ({ page }) => {
  const chat = newChat();
  await offered(page, "tg-control");
  await connect(page, chat);
  const updates = page.getByRole("switch", { name: t.updates });
  await expect(updates).toBeChecked({ timeout: slow(10_000) });

  await say(page, chat, "/stop");
  await ready(page, "/me/telegram");
  await expect(updates).not.toBeChecked();
  await updates.check();
  await expect(updates).toBeEnabled();
  await page.reload();
  await expect(updates).toBeChecked();

  await page.getByRole("button", { name: t.disconnect }).click();
  await page.getByRole("button", { name: t.disconnectConfirm }).click();
  await expect(page.getByText(t.disconnected)).toBeVisible();
  await connect(page, chat);
  await expect(updates).toBeChecked({ timeout: slow(10_000) });

  await say(page, chat, "/disconnect");
  await ready(page, "/me/telegram");
  await expect(page.getByRole("checkbox", { name: t.consent })).toBeVisible();
  await ready(page, "/me/privacy");
  await expect(page.getByText(/Updates on Telegram: stopped, on the website/)).toBeVisible();
});
