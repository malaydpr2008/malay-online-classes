import type { Schemas } from "@moc/api-client";
import type { Locale } from "@/i18n/routing";
import { serverApi } from "@/lib/api";
import { cachedFetch, softAtBuild } from "@/lib/cms";

/**
 * Typed course reads (specs/003-course-catalog/contracts/courses-api.md). Same caching as CMS pages:
 * tag `cms` (expired on publish) with a 5-minute safety net; soft failure during `next build`.
 */
export type CourseCard = Schemas["CourseCard"];
export type CourseDetail = Schemas["CourseDetail"];
export type LessonDetail = Schemas["LessonDetail"];
export type Masterclass = Schemas["Masterclass"];
export type LessonRef = Schemas["LessonRef"];
export type Chapter = Schemas["Chapter"];
export type DocumentRef = Schemas["DocumentRef"];
export type PathCard = Schemas["PathCard"];
export type Catalog = Schemas["Catalog"];
export type CatalogRows = Schemas["CatalogRows"];
export type SubjectDetail = Schemas["SubjectDetail"];
export type LearningPathDetail = Schemas["LearningPathDetail"];

/** Catalog query parameters taken from the page URL; the API decides what is valid. */
export const CATALOG_PARAMS = ["q", "subject", "format", "level", "language", "duration", "sort", "page"] as const;
export type SearchParams = Record<string, string | string[] | undefined>;

/** URL search params → the API query (repeatable values kept; unknown keys dropped). */
export function catalogQuery(searchParams: SearchParams, fixed: Record<string, string> = {}): URLSearchParams {
  const query = new URLSearchParams();
  for (const key of CATALOG_PARAMS) {
    if (key in fixed) continue;
    const value = searchParams[key];
    for (const item of Array.isArray(value) ? value : value ? [value] : []) query.append(key, item);
  }
  for (const [key, value] of Object.entries(fixed)) query.set(key, value);
  return query;
}

/** True when the URL asks for anything other than the default catalog (rows view). */
export function hasCatalogFilters(searchParams: SearchParams): boolean {
  return CATALOG_PARAMS.some((key) => searchParams[key] !== undefined && searchParams[key] !== "");
}

/** The landing data of a public course; null when there is none (404). */
export function getCourse(slug: string, locale: Locale): Promise<CourseDetail | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/courses/{slug}/", {
      params: { path: { slug }, query: { locale } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`courses: reading ${slug} failed (HTTP ${response.status})`);
    return data;
  }, null);
}

/** A public masterclass: course facts + its one video lesson (slice 004 US4); null otherwise. */
export function getMasterclass(slug: string, locale: Locale): Promise<Masterclass | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/masterclasses/{slug}/", {
      params: { path: { slug }, query: { locale } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`courses: reading masterclass ${slug} failed (HTTP ${response.status})`);
    return data;
  }, null);
}

/** The playable behind an embed token (published content only); null otherwise (slice 004 US5). */
export async function getEmbed(token: string): Promise<Schemas["Playable"] | null> {
  const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/videos/embed/{token}/", {
    params: { path: { token } },
  });
  if (response.status === 404) return null;
  if (!data) throw new Error(`videos: reading embed ${token} failed (HTTP ${response.status})`);
  return data;
}

/** Locale-prefixed URL of a locale-free path. */
export function localeUrl(path: string, locale: Locale): string {
  return locale === "en" ? path : `/${locale}${path}`;
}

/** A lesson with its neighbours and the course curriculum; null when it is not public. */
export function getLesson(course: string, lesson: string, locale: Locale): Promise<LessonDetail | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/courses/{slug}/lessons/{lesson}/", {
      params: { path: { slug: course, lesson }, query: { locale } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`courses: reading ${course}/${lesson} failed (HTTP ${response.status})`);
    return data;
  }, null);
}

/** Public course and lesson slugs (static params); empty when the API is absent at build time. */
export function getCoursePaths(): Promise<Schemas["CoursePaths"][]> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/courses/paths/");
    if (!data) throw new Error(`courses: listing paths failed (HTTP ${response.status})`);
    return data;
  }, []);
}

/** Filtered, sorted catalog results with facet counts (pages 1…page, for "Load more"). */
export async function getCatalog(query: URLSearchParams, locale: Locale): Promise<Catalog> {
  const list = (key: string) => query.getAll(key);
  const page = query.get("page");
  const q = query.get("q") ?? "";
  // searches are not kept in the data cache: free text would grow it without bound (slice 010)
  const fetcher = q
    ? (request: Request) => fetch(request, { signal: AbortSignal.timeout(3000), cache: "no-store" })
    : cachedFetch;
  const { data, response } = await serverApi({ fetch: fetcher }).GET("/api/v1/courses/", {
    params: {
      query: {
        locale,
        q: q || undefined,
        subject: list("subject"),
        format: list("format"),
        level: list("level"),
        language: list("language"),
        duration: list("duration"),
        sort: (query.get("sort") ?? undefined) as
          "relevance" | "recommended" | "newest" | "shortest" | "most_watched" | undefined,
        page: page ? Number(page) || 1 : undefined,
        through_page: page ? true : undefined,
      },
    },
  });
  if (!data) throw new Error(`courses: catalog failed (HTTP ${response.status})`);
  return data;
}

/** The unfiltered catalog's rows: featured, learning paths, one row per subject. */
export async function getCatalogRows(locale: Locale): Promise<CatalogRows> {
  const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/courses/rows/", {
    params: { query: { locale } },
  });
  if (!data) throw new Error(`courses: catalog rows failed (HTTP ${response.status})`);
  return data;
}

/** A subject page's data; null when the subject doesn't exist or is archived. */
export async function getSubject(slug: string, locale: Locale): Promise<SubjectDetail | null> {
  const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/subjects/{slug}/", {
    params: { path: { slug }, query: { locale } },
  });
  if (response.status === 404) return null;
  if (!data) throw new Error(`courses: subject ${slug} failed (HTTP ${response.status})`);
  return data;
}

/** Published learning paths (cards); empty when the API is absent at build time. */
export function getLearningPaths(locale: Locale): Promise<PathCard[]> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/learning-paths/", {
      params: { query: { locale } },
    });
    if (!data) throw new Error(`courses: learning paths failed (HTTP ${response.status})`);
    return data;
  }, []);
}

/** A published learning path with its courses in order; null when there is none. */
export function getLearningPath(slug: string, locale: Locale): Promise<LearningPathDetail | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/learning-paths/{slug}/", {
      params: { path: { slug }, query: { locale } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`courses: learning path ${slug} failed (HTTP ${response.status})`);
    return data;
  }, null);
}

/**
 * Old path → the current URL in this language (research R11), or null. Called only after a 404, so
 * live pages never pay for it. Locale-free paths in, locale-prefixed URL out.
 */
export async function resolveRedirect(path: string, locale: Locale): Promise<string | null> {
  try {
    const { data } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/redirects/resolve/", {
      params: { query: { path } },
    });
    if (!data) return null;
    return locale === "en" ? data.to : `/${locale}${data.to === "/" ? "" : data.to}`;
  } catch {
    return null; // no redirect service: plain 404
  }
}
