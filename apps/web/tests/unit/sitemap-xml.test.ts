// Slice 008 US3: sitemap XML (FR-018, research R8).
import { describe, expect, it, vi } from "vitest";

vi.stubEnv("NEXT_PUBLIC_SITE_URL", "https://example.org");
const { escapeXml, fileName, parseFile, sitemapIndexXml, urlsetXml } = await import("@/lib/sitemap");

describe("sitemap files", () => {
  it("names and parses section pages", () => {
    expect([fileName("courses", 1), fileName("courses", 2)]).toEqual(["courses.xml", "courses-2.xml"]);
    expect(parseFile("courses.xml")).toEqual({ section: "courses", page: 1 });
    expect(parseFile("lessons-12.xml")).toEqual({ section: "lessons", page: 12 });
    expect(parseFile("courses-1.xml")).toBeNull();
    expect(parseFile("../etc.xml")).toBeNull();
    expect(parseFile("courses.txt")).toBeNull();
  });

  it("indexes every page of every section", () => {
    const xml = sitemapIndexXml([
      { name: "courses", lastmod: "2026-11-09T05:00:00Z", pages: 1 },
      { name: "lessons", lastmod: null, pages: 2 },
    ]);
    expect(xml).toContain("<loc>https://example.org/sitemaps/courses.xml</loc><lastmod>2026-11-09T05:00:00Z</lastmod>");
    expect(xml).toContain("<loc>https://example.org/sitemaps/lessons.xml</loc></sitemap>");
    expect(xml).toContain("<loc>https://example.org/sitemaps/lessons-2.xml</loc>");
  });

  it("lists each language version with alternates only when both exist", () => {
    const xml = urlsetXml([
      { path: "/courses/a", lastmod: "2026-11-09T05:00:00Z", locales: ["en", "hi"] },
      { path: "/courses/b", lastmod: null, locales: ["en"] },
    ]);
    expect(xml.match(/<url>/g)).toHaveLength(3);
    expect(xml).toContain("<loc>https://example.org/hi/courses/a</loc>");
    expect(xml).toContain('<xhtml:link rel="alternate" hreflang="x-default" href="https://example.org/courses/a"/>');
    expect(xml).toContain("<url><loc>https://example.org/courses/b</loc></url>");
  });

  it("escapes XML", () => {
    expect(escapeXml(`a&b<"'>`)).toBe("a&amp;b&lt;&quot;&apos;&gt;");
  });
});
