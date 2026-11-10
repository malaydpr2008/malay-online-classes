// Slice 014 (SC-004, research R6): every E2E test fails on a Content-Security-Policy violation in one of
// our own documents. The CI stack serves the production router (infra/docker/caddy/Caddyfile.prod), so the
// whole suite proves the policy allows everything the site really uses. Specs import `test`/`expect` from
// here instead of "@playwright/test" (everything else is re-exported unchanged).
import { test as base } from "@playwright/test";

export * from "@playwright/test";

declare global {
  interface Window {
    __mocCspViolation?: (report: string) => void;
  }
}

export const test = base.extend<{ cspGuard: void }>({
  cspGuard: [
    async ({ context, baseURL }, use, testInfo) => {
      const ours = baseURL ? new URL(baseURL).origin : null;
      const violations: string[] = [];
      await context.exposeBinding("__mocCspViolation", ({ frame }, report: string) => {
        // Third-party frames (the YouTube player) enforce their own policies; only ours count.
        const frameOrigin = (() => {
          try {
            return new URL(frame.url()).origin;
          } catch {
            return null;
          }
        })();
        if (!ours || frameOrigin === ours) violations.push(`${report} (on ${frame.url()})`);
      });
      await context.addInitScript(() => {
        document.addEventListener("securitypolicyviolation", (event) => {
          const blocked = event.blockedURI || "inline";
          window.__mocCspViolation?.(`${event.effectiveDirective} blocked ${blocked}`);
        });
      });
      await use();
      if (violations.length) {
        await testInfo.attach("csp-violations", { body: violations.join("\n"), contentType: "text/plain" });
        throw new Error(`Content-Security-Policy violations:\n- ${[...new Set(violations)].join("\n- ")}`);
      }
    },
    { auto: true },
  ],
});
