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
export type LessonRef = Schemas["LessonRef"];
export type Chapter = Schemas["Chapter"];
export type DocumentRef = Schemas["DocumentRef"];
export type PathCard = Schemas["PathCard"];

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

/** Old path → current path (research R11). Null until redirects ship (US6) or when there is none. */
export async function resolveRedirect(_path: string): Promise<string | null> {
  return null;
}
