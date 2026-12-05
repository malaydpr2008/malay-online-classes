import { routing, type Locale } from "@/i18n/routing";
import { getFeed } from "@/lib/blog";
import { rssXml } from "@/lib/rss";

// refreshed with the site (tag `cms`) or every 5 minutes
export const revalidate = 300;

type Context = { params: Promise<{ locale: string }> };

/** /blog/feed.xml and /hi/blog/feed.xml (rewritten here in next.config.ts; 018 US4). */
export async function GET(_request: Request, { params }: Context): Promise<Response> {
  const { locale } = await params;
  if (!routing.locales.includes(locale as Locale)) return new Response("Not found", { status: 404 });
  const feed = await getFeed(locale as Locale);
  if (!feed) return new Response("The feed is unavailable", { status: 503 });
  const self = locale === "en" ? "/blog/feed.xml" : `/${locale}/blog/feed.xml`;
  return new Response(rssXml(feed, locale, self), {
    headers: { "Content-Type": "application/rss+xml; charset=utf-8" },
  });
}
