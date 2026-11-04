/**
 * A Learner's progress through the generated API client (browser only; contracts/progress-api.md).
 * Route-local: never import this from the shell or from CMS blocks (ESLint, 005 research R1).
 */
import { createApiClient, type Schemas } from "@moc/api-client";

export type LessonState = Schemas["LessonState"];
export type CourseProgress = Schemas["CourseProgressDetail"];

function csrf(): string {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]*)/)?.[1] ?? "";
}

let client: ReturnType<typeof createApiClient> | null = null;
function api() {
  client ??= createApiClient({ csrfToken: csrf });
  return client;
}

let csrfReady: Promise<unknown> | null = null;
/** Allauth's config endpoint sets the CSRF cookie. Needed once, before the first write. */
function ensureCsrf(): Promise<unknown> {
  if (csrf()) return Promise.resolve();
  csrfReady ??= fetch("/_allauth/browser/v1/config", { credentials: "include" }).catch(() => null);
  return csrfReady;
}

export async function fetchCourseProgress(courseKey: string, locale: string): Promise<CourseProgress | null> {
  const { data } = await api().GET("/api/v1/me/progress/courses/{course_key}/", {
    params: { path: { course_key: courseKey }, query: { locale: locale as "en" | "hi" } },
  });
  return data ?? null;
}

/** `keepalive` lets the last report survive the page closing (research R7). */
export async function sendReport(
  lessonKey: string,
  position: number,
  percent: number,
  keepalive = false,
): Promise<LessonState | null> {
  await ensureCsrf();
  const { data, response } = await api().PUT("/api/v1/me/progress/lessons/{lesson_key}/", {
    params: { path: { lesson_key: lessonKey } },
    body: { position, percent },
    keepalive,
  });
  if (!response.ok && response.status !== 404) throw new Error(String(response.status));
  return data ?? null;
}

export async function setComplete(lessonKey: string, complete: boolean): Promise<LessonState | null> {
  await ensureCsrf();
  const params = { path: { lesson_key: lessonKey } };
  const path = "/api/v1/me/progress/lessons/{lesson_key}/complete/";
  const { data } = complete ? await api().POST(path, { params }) : await api().DELETE(path, { params });
  return data ?? null;
}
