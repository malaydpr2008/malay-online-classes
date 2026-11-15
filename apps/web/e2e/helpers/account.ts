import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { expect, type Page } from "@playwright/test";
import { slow } from "./gate";
import en from "../../messages/en.json" with { type: "json" };
import { uniqueEmail, waitForCode } from "./mailpit";

export const PASSWORD = "Strong-pass-2026!";

export async function ready(page: Page, path: string) {
  await page.goto(path);
  await page.locator("html[data-hydrated]").waitFor({ state: "attached", timeout: slow(45_000) });
}

/** Creates a verified, signed-in user through the real UI + Mailpit; returns the email. */
export async function signUpAndVerify(page: Page, tag = "user", name = "Test Learner"): Promise<string> {
  const email = uniqueEmail(tag);
  await ready(page, "/auth/signup");
  const t0 = Date.now();
  await page.getByLabel(en.auth.signup.fullName).fill(name);
  await page.getByLabel(en.auth.signup.email).fill(email);
  await page.getByLabel(en.auth.signup.password, { exact: true }).fill(PASSWORD);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: en.auth.signup.submit }).click();
  await expect(page).toHaveURL(/\/auth\/verify/);
  await page.getByLabel(en.auth.verify.code).fill(await waitForCode(email, t0));
  await page.getByRole("button", { name: en.auth.verify.submit }).click();
  await expect(page.getByRole("button", { name: en.common.accountMenu })).toBeVisible({ timeout: slow(15_000) });
  return email;
}

/** A tiny valid PNG (1×1) for upload tests. */
export const PNG_1PX = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  "base64",
);

/**
 * Grants a role on the compose.ci.yml stack (`just e2e-ci` / CI) via `manage.py grant_role`.
 * Staff roles can't be self-assigned through the UI, so tests seed them like an operator would.
 */
export function grantRole(email: string, role: string) {
  manage("grant_role", email, role);
}

/** Runs `manage.py <args>` in the compose.ci.yml api container and returns its output. */
export function manage(...args: string[]): string {
  const compose = fileURLToPath(new URL("../../../../infra/docker/compose.ci.yml", import.meta.url));
  return execFileSync(
    "docker",
    // -p: never the dev project (the root .env's COMPOSE_PROJECT_NAME would otherwise win); the deploy
    // gate runs its own stack under another name (slice 014, scripts/gate/gate.sh)
    [
      "compose",
      "-p",
      process.env.E2E_COMPOSE_PROJECT ?? "moc-ci",
      "-f",
      compose,
      "exec",
      "-T",
      "api",
      "python",
      "manage.py",
      ...args,
    ],
    { stdio: "pipe", encoding: "utf8" },
  );
}
