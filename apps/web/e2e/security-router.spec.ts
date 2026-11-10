// Slice 014 (US3, SC-003; contract specs/014-production-ops/contracts/router.md): the production router
// (Caddyfile.prod, which the CI stack runs) sends the security headers on documents, API, admin and cards, keeps
// them off /_next/static (they would count in the JS budget), and answers 404 for every private path.
// `just e2e` (next start, no router) skips this file.
import { expect, test } from "./helpers/test";

test.skip(!process.env.E2E_BASE_URL, "needs the production router (CI stack: just e2e-ci)");

const HEADERS = {
  "content-security-policy": /default-src 'self';.*object-src 'none'/,
  "strict-transport-security": /max-age=31536000/,
  "x-content-type-options": /^nosniff$/,
  "referrer-policy": /^strict-origin-when-cross-origin$/,
  "x-frame-options": /^SAMEORIGIN$/,
  "permissions-policy": /camera=\(\)/,
};

function expectSecurityHeaders(headers: Record<string, string>, label: string) {
  for (const [name, pattern] of Object.entries(HEADERS)) {
    expect(headers[name], `${name} on ${label}`).toMatch(pattern);
  }
  expect(headers.server, `Server header on ${label}`).toBeUndefined();
}

test.describe("production router", () => {
  test("documents, API, admin and cards carry the security headers", async ({ request }) => {
    for (const path of ["/", "/hi", "/courses", "/api/v1/health/", "/admin/login/"]) {
      const response = await request.get(path, { maxRedirects: 0 });
      expect(response.status(), path).toBeLessThan(500);
      expectSecurityHeaders(response.headers(), path);
    }
    const home = await (await request.get("/")).text();
    const card = home.match(/<meta property="og:image" content="https?:\/\/[^/"]+(\/og\/[^"]+)"/)?.[1];
    expect(card, "the home page has a preview card").toBeTruthy();
    const cardResponse = await request.get(card!);
    expect(cardResponse.status()).toBe(200);
    expectSecurityHeaders(cardResponse.headers(), card!);
  });

  test("scripts carry no security headers (they would count in the JS budget)", async ({ request }) => {
    const home = await (await request.get("/")).text();
    const script = home.match(/<script[^>]+src="(\/_next\/static\/[^"]+\.js)"/)?.[1];
    expect(script).toBeTruthy();
    const response = await request.get(script!);
    expect(response.status()).toBe(200);
    const headers = response.headers();
    expect(headers["content-security-policy"]).toBeUndefined();
    expect(headers["strict-transport-security"]).toBeUndefined();
    expect(headers["permissions-policy"]).toBeUndefined();
    expect(headers.server).toBeUndefined();
  });

  test("API responses are private unless the API says otherwise", async ({ request }) => {
    const response = await request.get("/api/v1/me/session/");
    expect(response.headers()["cache-control"]).toMatch(/private|no-store|no-cache/);
  });

  test("private paths answer 404", async ({ request }) => {
    for (const path of [
      "/api/v1/internal/uploads/hook/",
      "/cms-revalidate",
      "/media/original_images/x.jpg",
      "/media/documents/x.pdf",
    ]) {
      const response = await request.get(path, { maxRedirects: 0 });
      expect(response.status(), path).toBe(404);
    }
  });
});
