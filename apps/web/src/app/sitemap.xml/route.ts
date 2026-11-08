import { getSitemapSections, sitemapIndexXml, xmlResponse } from "@/lib/sitemap";

// Rendered per request from the cached API read (tag `cms`): a publish shows up like any page.
export const dynamic = "force-dynamic";

/** /sitemap.xml: the index of /sitemaps/{section}.xml files (slice 008, research R8). */
export async function GET(): Promise<Response> {
  return xmlResponse(sitemapIndexXml(await getSitemapSections()));
}
