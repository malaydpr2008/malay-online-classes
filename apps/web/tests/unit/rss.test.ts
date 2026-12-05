// Slice 018 US4: the RSS 2.0 writer (absolute links, escaped text, self link).
import { describe, expect, it } from "vitest";
import { rssXml } from "@/lib/rss";
import { SITE_URL } from "@/lib/seo";

const feed = {
  title: "Blog",
  link: "/hi/blog",
  description: "",
  items: [
    {
      title: "Fish & chips <maths>",
      link: "/hi/blog/fish",
      dek: 'A "short" guide',
      published_at: "2026-12-04T20:00:00Z",
      authors: ["Asha Verma", "Ravi Kumar"],
      category: "Maths",
    },
  ],
};

describe("rssXml", () => {
  const xml = rssXml(feed, "hi", "/hi/blog/feed.xml");

  it("writes absolute, escaped items", () => {
    expect(xml).toContain("<title>Fish &amp; chips &lt;maths&gt;</title>");
    expect(xml).toContain(`<link>${SITE_URL}/hi/blog/fish</link>`);
    expect(xml).toContain(`<guid isPermaLink="true">${SITE_URL}/hi/blog/fish</guid>`);
    expect(xml).toContain("<description>A &quot;short&quot; guide</description>");
    expect(xml).toContain("<pubDate>Fri, 04 Dec 2026 20:00:00 GMT</pubDate>");
    expect(xml).toContain("<dc:creator>Asha Verma</dc:creator><dc:creator>Ravi Kumar</dc:creator>");
  });

  it("describes the channel and links to itself", () => {
    expect(xml.startsWith('<?xml version="1.0" encoding="UTF-8"?>')).toBe(true);
    expect(xml).toContain("<language>hi</language>");
    expect(xml).toContain(`<atom:link href="${SITE_URL}/hi/blog/feed.xml" rel="self" type="application/rss+xml"/>`);
    expect(xml).toContain("<description>Blog</description>"); // falls back to the title
  });
});
