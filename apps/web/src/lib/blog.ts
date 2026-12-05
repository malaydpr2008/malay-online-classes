import type { Schemas } from "@moc/api-client";
import type { Locale } from "@/i18n/routing";
import { serverApi } from "@/lib/api";
import { cachedFetch, softAtBuild } from "@/lib/cms";

/**
 * Typed blog reads for server pages (specs/018-blog/contracts/api.md). Same caching as the other
 * CMS reads: tag `cms` (expired on publish) with a 5-minute safety net; soft failure at build.
 * A null result means "not public" (draft blog, unknown article, page or filter): the route 404s.
 */
export type ArticleCard = Schemas["ArticleCard"];
export type ArticleDetail = Schemas["ArticleDetail"];
export type ArticleList = Schemas["ArticleList"];
export type Blog = Schemas["Blog"];
export type BlogFilter = { category?: string; tag?: string; author?: string };

export const BLOG_PATH = "/blog";

/** Locale-free path of a list page: `/blog`, `/blog/page/3`, `/blog/category/maths/page/2`… */
export function listPath(base: string, page: number): string {
  return page > 1 ? `${base}/page/${page}` : base;
}

/** A route's page segment → a page number ≥ 2, or null (1 and anything else are handled by the route). */
export function pageNumber(segment: string): number | null {
  if (!/^[1-9][0-9]{0,5}$/.test(segment)) return null;
  return Number(segment);
}

export function getBlog(locale: Locale): Promise<Blog | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/blog/", {
      params: { query: { locale } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`blog: reading the blog failed (HTTP ${response.status})`);
    return data;
  }, null);
}

export function getArticles(locale: Locale, page = 1, filter: BlogFilter = {}): Promise<ArticleList | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/blog/articles/", {
      params: { query: { locale, page, ...filter } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`blog: listing articles failed (HTTP ${response.status})`);
    return data;
  }, null);
}

export function getArticle(slug: string, locale: Locale): Promise<ArticleDetail | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/blog/articles/{slug}/", {
      params: { path: { slug }, query: { locale } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`blog: reading ${slug} failed (HTTP ${response.status})`);
    return data;
  }, null);
}

export type BlogFeed = Schemas["Feed"];

/** The latest 50 articles written in `locale` (no fallbacks); empty while the blog is a draft. */
export function getFeed(locale: Locale): Promise<BlogFeed | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/blog/feed/", {
      params: { query: { locale } },
    });
    if (!data) throw new Error(`blog: reading the feed failed (HTTP ${response.status})`);
    return data;
  }, null);
}
