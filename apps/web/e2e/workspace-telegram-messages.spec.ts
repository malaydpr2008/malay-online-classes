// Slice 022 · US2 and US3: staff save a text, start a message to members from it, choose who gets it, send it and delete
// it everywhere. Everything is reached from the menu by buttons (FR-002, SC-005). The message is only for people in this
// test's own group: the other tests' members must not get it. Needs the compose.ci.yml stack (fake Telegram).
import { expect, test } from "./helpers/test";
import { slow } from "./helpers/gate";
import { callsTo, comeIn, sentTo } from "./helpers/telegram";
import { adminWithGroup, fromMenu, noAxeProblems, save, write } from "./helpers/telegram-staff";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

test("an Admin saves a text and sends it to the members in a group", async ({ page }) => {
  test.setTimeout(slow(180_000));
  const { own, group, title } = await adminWithGroup(page);
  const words = `No class on Monday ${Math.abs(group)}`;
  const name = `Holiday ${Math.abs(group)}`;
  await comeIn(page, group, own);

  await fromMenu(page, "Saved texts");
  await page.getByRole("link", { name: "Add saved text" }).first().click();
  await page.locator('[name="name"]').fill(name);
  await write(page, words);
  await write(page, "सोमवार को कक्षा नहीं", "body_hi");
  await save(page);
  await page.getByRole("link", { name: new RegExp(`^Message members with it.*${name}`) }).click();

  await expect(page.locator('[data-contentpath="body"] [contenteditable="true"]')).toHaveText(words);
  await noAxeProblems(page);
  await page.getByText("Only people in a group or channel", { exact: true }).first().click();
  await page.getByRole("checkbox", { name: title }).check();
  await save(page);

  await expect(page.getByTestId("post-status")).toHaveText("Draft");
  await expect(page.getByTestId("message-numbers")).toContainText("1 person will get it.");
  await expect(page.getByTestId("post-preview")).toContainText(words);
  await expect(page.getByTestId("post-preview-hi")).toContainText("सोमवार");
  await noAxeProblems(page);
  expect(sentTo(own)).not.toContain(words); // saving never sends

  // left without sending: its own list leads back to it
  await fromMenu(page, "Messages to members");
  await noAxeProblems(page);
  await page.getByRole("link", { name: new RegExp(`^Send or schedule.*${words}`) }).click();
  await page.getByText(/^Send it now to 1 person$/).click();
  await page.getByRole("button", { name: "Yes, send it now" }).click();
  await expect(page.getByTestId("message-got")).toContainText("1 person got it.", { timeout: slow(20_000) });
  await expect(page.getByTestId("post-status")).toHaveText("Sent");
  expect(sentTo(own).filter((text) => text === words)).toHaveLength(1);
  expect(sentTo(group)).not.toContain(words);
  await noAxeProblems(page);

  await page.getByText("Delete it everywhere", { exact: true }).click();
  await page.getByRole("button", { name: "Yes, delete it everywhere" }).click();
  await expect.poll(() => callsTo(own).at(-1)?.method, { timeout: slow(20_000) }).toBe("deleteMessages");
  await expect(page.getByTestId("post-status")).toHaveText("Deleted everywhere", { timeout: slow(20_000) });
  await page.getByRole("link", { name: "All messages to members" }).click();
  await expect(page.getByTestId("member-messages")).toContainText(words);

  // the saved text is still there, unchanged
  await fromMenu(page, "Saved texts");
  await page.getByRole("link", { name: new RegExp(`^Write a post with it.*${name}`) }).click();
  await expect(page.locator('[data-contentpath="body"] [contenteditable="true"]')).toHaveText(words);
  await expect(page.getByTestId("saved-texts")).toContainText(`${name}, Hindi`);
});
