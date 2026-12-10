// What the specs of the Telegram menu share (slices 021 and 022). Staff find everything from the menu: these
// helpers press the same buttons and never open an address of the workspace.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";
import en from "../../messages/en.json" with { type: "json" };
import { slow } from "./gate";
import { staffWithTwoFactor } from "./staff";
import { addBot, connect, newChat, newGroup } from "./telegram";

const CHATS = "/cms-admin/telegram/chats/";

/** An Admin with their own Telegram connected, on Telegram → Chats, with our bot in a new group. */
export async function adminWithGroup(page: Page) {
  const own = newChat();
  const group = newGroup();
  const title = `Class ${group}`;
  await staffWithTwoFactor(page, "Admin", CHATS);
  await expect(page.getByTestId("telegram-connect-first")).toBeVisible();
  await connect(page, own);
  await expect(page.getByText(en.me.telegram.phoneNotShared)).toBeVisible({ timeout: slow(10_000) });
  await addBot(page, group, title, own);
  await page.goto(CHATS);
  await page.getByTestId("telegram-chats").getByRole("link", { name: title }).click();
  await expect(page.getByTestId("chat-facts")).toContainText(title);
  return { own, group, title };
}

/** Telegram → … in the menu at the left. */
export async function fromMenu(page: Page, item: string) {
  const menu = page.getByRole("navigation", { name: "Main menu" });
  await menu.getByRole("button", { name: "Telegram", exact: true }).click();
  await menu.getByRole("link", { name: item, exact: true }).click();
  await expect(page.locator("#main")).toBeVisible();
}

/** Writes into one of the form's text boxes; what was there goes. */
export async function write(page: Page, text: string, field = "body") {
  const box = page.locator(`[data-contentpath="${field}"] [contenteditable="true"]`);
  await box.click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.type(text);
  // the editor hands its text to the form a quarter of a second after the last key
  await expect(page.locator(`[name="${field}"]`)).toHaveValue(new RegExp(text));
}

/** The form's one button at the bottom. */
export const save = (page: Page) =>
  page.getByRole("navigation", { name: "Actions (footer)" }).getByRole("button").first().click();

export async function noAxeProblems(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .include(".workspace-page")
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  // soft: one run names every problem on every page
  expect.soft(violations.map((v) => `${v.id}: ${v.nodes.map((node) => node.html).join(" ")}`)).toEqual([]);
}
