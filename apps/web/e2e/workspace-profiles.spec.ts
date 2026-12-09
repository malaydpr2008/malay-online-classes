// Slice 019 · member profiles in the staff workspace. US3: Reports → Learners filters and CSV.
// US4: Settings → Profile questions. Needs the compose.ci.yml stack (Admins with 2FA).
import { readFile } from "node:fs/promises";
import type { Browser } from "@playwright/test";
import { expect, test } from "./helpers/test";
import en from "../messages/en.json" with { type: "json" };
import { ready, signUpAndVerify } from "./helpers/account";
import { staffWithTwoFactor } from "./helpers/staff";

test.skip(({ browserName }) => browserName === "webkit", "account flows run once (desktop Chromium)");

const LEARNERS = "/cms-admin/reports/learners/";
const QUESTIONS = "/cms-admin/snippets/profiles/profilequestion/";

/** A member in their own browser context who answers on /me; returns their name. */
async function memberWithAnswers(
  browser: Browser,
  name: string,
  pick: (page: import("@playwright/test").Page) => Promise<void>,
) {
  const context = await browser.newContext();
  const page = await context.newPage();
  await signUpAndVerify(page, "ws-profile", name);
  await ready(page, "/me");
  await pick(page);
  const details = page.locator("[data-profile-details]");
  await details.getByRole("button", { name: en.me.details.save }).click();
  await expect(details.getByText(en.me.details.saved)).toBeVisible();
  await context.close();
}

test("an Admin filters Learners by profile answers and downloads the same rows", async ({ page, browser }) => {
  const town = `Pratapgarh${Date.now() % 1_000_000}`; // unique to this run
  const match = `Match ${town}`;
  const other = `Other ${town}`;
  await memberWithAnswers(browser, match, async (member) => {
    const details = member.locator("[data-profile-details]");
    await details.getByLabel("I am a").selectOption("student");
    await details.getByLabel("Class / course / exam").selectOption("class-10");
    await details.getByLabel("State").selectOption("rajasthan");
    await details.getByLabel("City / town").fill(town);
  });
  await memberWithAnswers(browser, other, async (member) => {
    const details = member.locator("[data-profile-details]");
    await details.getByLabel("I am a").selectOption("student");
    await details.getByLabel("Class / course / exam").selectOption("class-12");
    await details.getByLabel("State").selectOption("rajasthan");
    await details.getByLabel("City / town").fill(town);
  });

  await staffWithTwoFactor(page, "Admin", LEARNERS);
  const form = page.getByTestId("learners-search");
  await form.getByTestId("learners-profile-filters").locator("summary").click();
  await form.getByLabel("I am a").selectOption("student");
  await form.getByLabel("Class / course / exam").selectOption("class-10");
  await form.getByLabel("State").selectOption("rajasthan");
  await form.getByLabel("City / town contains").fill(town);
  await form.getByRole("button", { name: "Search" }).click();

  const table = page.getByTestId("learners-table");
  await expect(table.getByRole("link", { name: match })).toBeVisible();
  await expect(table.getByRole("link", { name: other })).toHaveCount(0);
  await expect(page.getByTestId("learners-count")).toContainText("1 account");

  const [download] = await Promise.all([page.waitForEvent("download"), page.getByTestId("learners-csv").click()]);
  const text = await readFile((await download.path())!, "utf8");
  const lines = text.trim().split("\n");
  expect(lines).toHaveLength(2);
  expect(lines[0]).toContain("Class / course / exam");
  expect(lines[1]).toContain(match);
  expect(lines[1]).toContain("Class 10");

  await table.getByRole("link", { name: match }).click();
  await expect(page.getByTestId("learner-profile")).toContainText("Rajasthan");
  await expect(page.getByTestId("learner-profile")).toContainText(town);
});

test("an Admin adds a question with Hindi wording; members answer it; archiving removes it", async ({
  page,
  browser,
}) => {
  const key = `board-${Date.now() % 1_000_000}`;
  const label = `Board ${key}`;
  await staffWithTwoFactor(page, "Admin", `${QUESTIONS}add/`);
  await page.locator('input[name="key"]').fill(key);
  await page.getByLabel("Kind").selectOption("choice");
  await page.getByLabel("Question (English)").fill(label);
  await page.getByLabel("Question (Hindi)").fill(`बोर्ड ${key}`);
  const choices: [string, string, string][] = [
    ["cbse", "CBSE", "सीबीएसई"],
    ["rbse", "RBSE", "आरबीएसई"],
  ];
  for (const [index, [choiceKey, en_, hi]] of choices.entries()) {
    await page.getByRole("button", { name: "Add choice" }).click();
    await page.locator(`[name="choices-${index}-key"]`).fill(choiceKey);
    await page.locator(`[name="choices-${index}-label_en"]`).fill(en_);
    await page.locator(`[name="choices-${index}-label_hi"]`).fill(hi);
  }
  await page.getByRole("navigation", { name: "Actions (footer)" }).getByRole("button").first().click();
  await expect(page.getByText(label).first()).toBeVisible();

  const context = await browser.newContext();
  const member = await context.newPage();
  await signUpAndVerify(member, "ws-board", "Board Member");
  await ready(member, "/hi/me");
  await expect(member.locator("[data-profile-details]").getByLabel(`बोर्ड ${key}`)).toBeVisible();
  await ready(member, "/me");
  const details = member.locator("[data-profile-details]");
  await details.getByLabel(label).selectOption("rbse");
  await details.getByRole("button", { name: en.me.details.save }).click();
  await expect(details.getByText(en.me.details.saved)).toBeVisible();

  await page.goto(`${LEARNERS}?a_${key}=rbse`);
  await expect(page.getByTestId("learners-table").getByRole("link", { name: "Board Member" })).toBeVisible();

  // archive it: gone from /me, nothing deleted
  await page.goto(`${QUESTIONS}?q=${key}`);
  await page.getByRole("link", { name: label }).click();
  await page.locator('input[name="archived"]').check();
  await page.getByRole("navigation", { name: "Actions (footer)" }).getByRole("button").first().click();
  await ready(member, "/me");
  await expect(member.locator("[data-profile-details]").getByLabel("I am a")).toBeVisible();
  await expect(member.locator("[data-profile-details]").getByLabel(label)).toHaveCount(0);
  await context.close();
});
