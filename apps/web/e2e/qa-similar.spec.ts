// Slice 010 US4 (FR-017, FR-018, SC-007): while a Learner types a question on /answers/ask, already
// answered Questions about the same thing appear (opening in a new tab); unrelated text shows nothing;
// sending is unchanged. Data: seed_qa (demo-q04 is "speed and velocity"). Needs the compose.ci.yml stack.
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import en from "../messages/en.json" with { type: "json" };
import { ready, signUpAndVerify } from "./helpers/account";

test("similar answered questions appear while typing and open in a new tab", async ({ page, context }) => {
  await signUpAndVerify(page, "similar");
  await ready(page, "/answers/ask");
  const title = page.getByLabel(en.qa.fieldTitle);
  await title.pressSequentially("How is velocity different from speed?", { delay: 20 });
  const box = page.getByTestId("similar-questions");
  await expect(box.getByRole("heading", { name: en.qa.similarTitle })).toBeVisible();
  const link = box.getByRole("link", { name: /speed and velocity/i }).first();
  await expect(link).toHaveAttribute("target", "_blank");
  const [opened] = await Promise.all([context.waitForEvent("page"), link.click()]);
  await opened.waitForLoadState();
  expect(opened.url()).toMatch(/\/answers\/demo-q(04|14|24)$/);
  await opened.close();
  await expect(title).toHaveValue("How is velocity different from speed?"); // the draft is kept

  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations.filter((v) => v.impact === "serious" || v.impact === "critical")).toEqual([]);

  await title.fill("How do I bake a chocolate cake at home?");
  await expect(box.getByRole("link")).toHaveCount(0, { timeout: 5000 });
  await page.getByRole("button", { name: en.qa.submit }).click(); // suggestions never block sending
  await expect(page.getByText(en.qa.submitted)).toBeVisible();
});
