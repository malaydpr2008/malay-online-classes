// Slice 008 US3: robots.txt per environment (FR-017, FR-021, research R9).
import { afterEach, describe, expect, it, vi } from "vitest";

async function robots(indexable: boolean) {
  vi.resetModules();
  vi.stubEnv("SEO_INDEXABLE", indexable ? "true" : "false");
  vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://example.org");
  return (await import("@/app/robots")).default();
}

afterEach(() => vi.unstubAllEnvs());

describe("robots.txt", () => {
  it("blocks everything when indexing is off", async () => {
    expect(await robots(false)).toEqual({ rules: { userAgent: "*", disallow: "/" } });
  });

  it("allows public pages, hides private areas in both languages and names the sitemap", async () => {
    const result = await robots(true);
    expect(result.sitemap).toBe("https://example.org/sitemap.xml");
    const rules = result.rules as { allow: string; disallow: string[] };
    expect(rules.allow).toBe("/");
    for (const path of ["/me/", "/hi/me/", "/auth/", "/cms-preview/", "/api/", "/cms-admin/", "/admin/", "/dev/"]) {
      expect(rules.disallow).toContain(path);
    }
    expect(rules.disallow).toEqual(expect.arrayContaining(["/search", "/hi/search"])); // any query (slice 010)
    expect(rules.disallow.some((path) => path.startsWith("/embed") || path.startsWith("/courses"))).toBe(false);
  });
});
