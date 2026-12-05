import type { BlogFeed } from "@/lib/blog";
import { absoluteUrl } from "@/lib/seo";
import { escapeXml } from "@/lib/sitemap";

/** RSS 2.0 for a blog feed (018 US4): absolute links, escaped text, `atom:link rel="self"`. */
export function rssXml(feed: BlogFeed, language: string, selfPath: string): string {
  const items = feed.items
    .map((item) => {
      const link = escapeXml(absoluteUrl(item.link));
      const creators = item.authors.map((name) => `<dc:creator>${escapeXml(name)}</dc:creator>`).join("");
      const category = item.category ? `<category>${escapeXml(item.category)}</category>` : "";
      return (
        `<item><title>${escapeXml(item.title)}</title><link>${link}</link>` +
        `<guid isPermaLink="true">${link}</guid><description>${escapeXml(item.dek)}</description>` +
        `<pubDate>${new Date(item.published_at).toUTCString()}</pubDate>${creators}${category}</item>`
      );
    })
    .join("");
  return (
    `<?xml version="1.0" encoding="UTF-8"?>\n` +
    `<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">` +
    `<channel><title>${escapeXml(feed.title)}</title><link>${escapeXml(absoluteUrl(feed.link))}</link>` +
    `<description>${escapeXml(feed.description || feed.title)}</description><language>${language}</language>` +
    `<atom:link href="${escapeXml(absoluteUrl(selfPath))}" rel="self" type="application/rss+xml"/>` +
    `${items}</channel></rss>\n`
  );
}
