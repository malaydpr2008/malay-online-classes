import type { Schemas } from "@moc/api-client";
import type { Locale } from "@/i18n/routing";
import { serverApi } from "@/lib/api";
import { cachedFetch, softAtBuild } from "@/lib/cms";

/**
 * Typed Q&A reads for server pages (specs/007-video-qa/contracts/qa-api.md). Same caching as the
 * courses API: tag `cms` (expired on publish) with a 5-minute safety net; soft failure at build.
 */
export type QuestionCard = Schemas["QuestionCard"];
export type QuestionDetail = Schemas["QuestionDetail"];
export type QuestionList = Schemas["QuestionList"];

export const QUESTION_PARAMS = ["subject", "tag", "sort", "q", "page"] as const;
export type QuestionParams = Partial<Record<(typeof QUESTION_PARAMS)[number], string>>;
type SearchParams = Record<string, string | string[] | undefined>;

/** The page URL's query → the list query (first value of each known key; the API validates). */
export function questionParams(search: SearchParams): QuestionParams {
  const params: QuestionParams = {};
  for (const key of QUESTION_PARAMS) {
    const value = search[key];
    const first = Array.isArray(value) ? value[0] : value;
    if (first) params[key] = first.slice(0, 100);
  }
  return params;
}

/** Locale-free `/answers?…` for the same list with some values changed (`undefined` removes one). */
export function answersHref(current: QuestionParams, changes: QuestionParams = {}): string {
  const merged: QuestionParams = { ...current, ...changes };
  const query = new URLSearchParams();
  for (const key of QUESTION_PARAMS) {
    const value = merged[key];
    if (value) query.set(key, value);
  }
  const text = query.toString();
  return text ? `/answers?${text}` : "/answers";
}

const EMPTY: QuestionList = {
  page_id: null,
  count: 0,
  next_page: null,
  results: [],
  facets: { subjects: [], tags: [] },
};

/** One list view: pages 1…page (for "Load more" without JavaScript), facets and the total. */
export function getQuestions(params: QuestionParams, locale: Locale): Promise<QuestionList> {
  const page = params.page ? Number(params.page) || 1 : undefined;
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/questions/", {
      params: {
        query: {
          locale,
          subject: params.subject,
          tag: params.tag,
          sort: params.sort === "liked" ? "liked" : undefined,
          q: params.q,
          page,
          through_page: page ? true : undefined,
        },
      },
    });
    if (!data) throw new Error(`qa: listing questions failed (HTTP ${response.status})`);
    return data;
  }, EMPTY);
}

/** A public Question; null when there is none (404). */
export function getQuestion(slug: string, locale: Locale): Promise<QuestionDetail | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/questions/{slug}/", {
      params: { path: { slug }, query: { locale } },
    });
    if (response.status === 404) return null;
    if (!data) throw new Error(`qa: reading ${slug} failed (HTTP ${response.status})`);
    return data;
  }, null);
}
