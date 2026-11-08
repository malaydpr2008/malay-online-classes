import type { Schemas } from "@moc/api-client";
import { serverApi } from "@/lib/api";
import { cachedFetch, softAtBuild } from "@/lib/cms";
import { absoluteUrl, localePath } from "@/lib/seo";

/** Sitemaps (slice 008, research R8): the API decides what is public; this file only writes XML. */
export type SitemapSection = Schemas["SitemapSection"];
export type SitemapEntry = Schemas["SitemapEntry"];
export type SectionName = SitemapSection["name"];

const XML = '<?xml version="1.0" encoding="UTF-8"?>';

export function escapeXml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&apos;");
}

/** `courses.xml` → page 1, `courses-2.xml` → page 2 (null when the name is not a sitemap file). */
export function parseFile(file: string): { section: string; page: number } | null {
  const match = /^([a-z]+)(?:-([2-9]|[1-9]\d+))?\.xml$/.exec(file);
  return match ? { section: match[1]!, page: Number(match[2] ?? 1) } : null;
}

export function fileName(section: string, page: number): string {
  return page === 1 ? `${section}.xml` : `${section}-${page}.xml`;
}

const lastmod = (value: string | null | undefined) => (value ? `<lastmod>${value}</lastmod>` : "");

export function sitemapIndexXml(sections: SitemapSection[]): string {
  const items = sections.flatMap((section) =>
    Array.from({ length: Math.max(section.pages, 1) }, (_, i) => {
      const loc = escapeXml(absoluteUrl(`/sitemaps/${fileName(section.name, i + 1)}`));
      return `<sitemap><loc>${loc}</loc>${lastmod(section.lastmod)}</sitemap>`;
    }),
  );
  return `${XML}<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${items.join("")}</sitemapindex>`;
}

/** One <url> per language version; both list each other (and x-default) when both exist. */
export function urlsetXml(entries: SitemapEntry[]): string {
  const urls = entries.flatMap((entry) => {
    const both = entry.locales.includes("en") && entry.locales.includes("hi");
    const links = both
      ? [
          ["en", localePath(entry.path, "en")],
          ["hi", localePath(entry.path, "hi")],
          ["x-default", localePath(entry.path, "en")],
        ]
          .map(
            ([lang, path]) =>
              `<xhtml:link rel="alternate" hreflang="${lang}" href="${escapeXml(absoluteUrl(path!))}"/>`,
          )
          .join("")
      : "";
    return entry.locales.map((locale) => {
      const loc = escapeXml(absoluteUrl(localePath(entry.path, locale as "en" | "hi")));
      return `<url><loc>${loc}</loc>${lastmod(entry.lastmod)}${links}</url>`;
    });
  });
  return `${XML}<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">${urls.join("")}</urlset>`;
}

export function getSitemapSections(): Promise<SitemapSection[]> {
  return softAtBuild(async () => {
    const { data } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/seo/sitemap/");
    if (!data) throw new Error("sitemap: index failed");
    return data.sections;
  }, []);
}

/** A section's entries, or null when the section or page doesn't exist. */
export async function getSitemapEntries(section: string, page: number): Promise<SitemapEntry[] | null> {
  const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/seo/sitemap/{section}/", {
    params: { path: { section }, query: { page } },
  });
  if (response.status === 404) return null;
  if (!data) throw new Error(`sitemap: ${section} failed (HTTP ${response.status})`);
  return data.entries;
}

export function xmlResponse(body: string): Response {
  return new Response(body, {
    headers: { "Content-Type": "application/xml; charset=utf-8", "Cache-Control": "public, max-age=300" },
  });
}
