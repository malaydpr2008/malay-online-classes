import { getSitemapEntries, parseFile, urlsetXml, xmlResponse } from "@/lib/sitemap";

export const dynamic = "force-dynamic";

type Context = { params: Promise<{ file: string }> };

/** /sitemaps/{section}.xml and /sitemaps/{section}-{n}.xml (slice 008, research R8). */
export async function GET(_request: Request, { params }: Context): Promise<Response> {
  const parsed = parseFile((await params).file);
  const entries = parsed ? await getSitemapEntries(parsed.section, parsed.page) : null;
  if (!entries) return new Response("Not found", { status: 404 });
  return xmlResponse(urlsetXml(entries));
}
