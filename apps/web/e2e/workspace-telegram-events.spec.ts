// Slice 022 · US1: staff make an event, announce it in a group, see who comes, change it and cancel it. Everything is
// reached from the menu by buttons (FR-002, SC-005). Needs the compose.ci.yml stack (fake Telegram).
import { expect, test } from "./helpers/test";
import { slow } from "./helpers/gate";
import { buttonsIn, callsTo, newChat, sentTo, tap } from "./helpers/telegram";
import { adminWithGroup, fromMenu, noAxeProblems, save, write } from "./helpers/telegram-staff";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

/** Two days from now at 17:00, as the form wants it. */
function inTwoDays() {
  const day = new Date(Date.now() + 48 * 3600_000);
  return `${day.toISOString().slice(0, 10)} 17:00`;
}

test("an Admin announces an event, sees who comes, moves it and cancels it", async ({ page }) => {
  test.setTimeout(slow(180_000));
  const { own, group, title } = await adminWithGroup(page);
  const name = `Doubt session ${Math.abs(group)}`;

  await fromMenu(page, "Events");
  await page.getByRole("link", { name: "Add Telegram event" }).first().click();
  await page.locator('[name="title"]').fill(name);
  await page.locator('[name="starts_at"]').fill(inTwoDays());
  await page.keyboard.press("Escape"); // the calendar
  await page.locator('[name="place"]').fill("Our centre");
  await page.locator('[name="link"]').fill("https://example.com/meeting");
  await write(page, "Bring your questions");
  await page.getByRole("checkbox", { name: title }).check();
  await save(page);

  await expect(page.getByTestId("event-status")).toHaveText("Draft");
  await expect(page.getByTestId("event-preview")).toContainText("5:00 pm");
  await expect(page.getByTestId("event-targets")).toContainText(title);
  await noAxeProblems(page);
  expect(sentTo(group).filter((text) => text.includes(name))).toHaveLength(0); // saving never sends

  // left without announcing: the list leads back to it
  await page.getByRole("link", { name: "All events" }).click();
  await page.getByRole("link", { name: new RegExp(`^Announce or schedule.*${name}`) }).click();
  await page.getByRole("button", { name: "Send to me only" }).click();
  await expect.poll(() => sentTo(own).some((text) => text.includes(name))).toBe(true);

  await page.getByText(/^Announce it now to 1 chat$/).click();
  await page.getByRole("button", { name: "Yes, announce it now" }).click();
  await expect(page.getByTestId("event-sent")).toContainText("1 of 1 chat", { timeout: slow(20_000) });
  await expect(page.getByTestId("event-status")).toHaveText("Announced");
  expect(sentTo(group).filter((text) => text.includes(name))).toHaveLength(1);

  expect(await tap(page, group, "Going", own)).toContain("You're going");
  expect(await tap(page, group, "Going", newChat())).toContain("You're going");
  expect(await tap(page, group, "Maybe", newChat())).toContain("maybe");
  await expect
    .poll(() => buttonsIn(group).map((button) => button.text), { timeout: slow(30_000) })
    .toEqual(["✅ Going · 2", "🤔 Maybe · 1", "❌ Can't", "Open the link"]);

  await fromMenu(page, "Events");
  await page.getByRole("link", { name: new RegExp(`^See answers.*${name}`) }).click();
  await expect(page.getByTestId("event-answers")).toContainText("Going: 2");
  await expect(page.getByTestId("event-answers")).toContainText("Admin Tester and 1 not registered");
  await noAxeProblems(page);

  await page.getByRole("link", { name: "Change", exact: true }).click();
  await page.locator('[name="place"]').fill("Room 2");
  await save(page);
  await expect
    .poll(() => callsTo(group).filter((call) => call.method === "editMessageText").length, { timeout: slow(20_000) })
    .toBe(1);
  expect(sentTo(group).at(-1)).toContain("Room 2");
  await page.getByText("Tell everybody about the change", { exact: true }).click();
  await page.getByRole("button", { name: "Yes, tell them" }).click();
  await expect.poll(() => sentTo(own).at(-1), { timeout: slow(20_000) }).toContain("Changed");
  await expect(page.locator('[data-part="changed"][data-state="sent"]')).toHaveCount(2, { timeout: slow(20_000) });

  await page.getByText("Cancel the event", { exact: true }).click();
  await page.getByRole("button", { name: "Yes, cancel it" }).click();
  await expect(page.getByTestId("event-status")).toHaveText("Cancelled");
  await expect.poll(() => sentTo(own).at(-1), { timeout: slow(20_000) }).toContain("Cancelled");
  expect(await tap(page, group, "Going", own)).toContain("cancelled"); // a button Telegram still shows somebody
  await expect(page.locator('[data-part="cancelled"][data-state="sent"]')).toHaveCount(2, { timeout: slow(20_000) });
  await noAxeProblems(page);
});
