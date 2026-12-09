// Slice 020 · Telegram in the staff workspace. US3: Settings → Telegram opens it to members. US4: Reports →
// Learners. The only spec that turns the switch (it is one for the whole site), so it runs in order.
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import { ready, signUpAndVerify } from "./helpers/account";
import { slow } from "./helpers/gate";
import { staffWithTwoFactor } from "./helpers/staff";
import { connect, newChat, newPhone, sentTo, sharePhone } from "./helpers/telegram";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

const SETTINGS = "/cms-admin/telegram/";

test("an Admin opens Telegram to members, tests it, and finds a connected Learner", async ({ page, browser }) => {
  test.setTimeout(slow(180_000));
  const name = `Telegram ${Date.now() % 1_000_000}`;
  const phone = newPhone();
  const context = await browser.newContext();
  const member = await context.newPage();
  await signUpAndVerify(member, "ws-telegram", name);
  await ready(member, "/me/telegram");
  await expect(member.getByText(en.me.telegram.unavailable)).toBeVisible(); // staff only at first (D10)

  await staffWithTwoFactor(page, "Admin", SETTINGS);
  await expect(page.getByTestId("telegram-status")).toContainText("@MalayOnlineClassesBot");
  await page.getByTestId("telegram-switch").getByRole("button").click();
  await expect(page.getByTestId("telegram-open")).toBeVisible();

  try {
    const chat = newChat();
    await ready(member, "/me");
    await expect(member.locator("[data-telegram-card]")).toBeVisible();
    await connect(member, chat);
    await expect(member.getByText(en.me.telegram.phoneNotShared)).toBeVisible({ timeout: slow(10_000) });
    await sharePhone(member, chat, phone.stored);
    await expect(member.getByText(en.me.telegram.phoneVerified)).toBeVisible({ timeout: slow(10_000) });

    // the test message goes to the Admin's own Telegram
    const own = newChat();
    await connect(page, own);
    await expect(page.getByText(en.me.telegram.phoneNotShared)).toBeVisible({ timeout: slow(10_000) });
    await page.goto(SETTINGS);
    await page.getByTestId("telegram-test").getByRole("button").click();
    await expect.poll(() => sentTo(own).some((text) => text.includes("Telegram is working"))).toBe(true);
  } finally {
    await page.goto(SETTINGS);
    await page.getByTestId("telegram-switch").getByRole("button").click();
  }
  await expect(page.getByTestId("telegram-staff-only")).toBeVisible();

  await page.goto(`/cms-admin/reports/learners/?telegram=connected&verified=yes&q=${encodeURIComponent(name)}`);
  const row = page.getByTestId("learners-table").getByRole("link", { name });
  await expect(row).toBeVisible();
  await row.click();
  await expect(page.getByText(`${phone.stored} (verified)`)).toBeVisible();
  await context.close();
});
