/**
 * Site search through the generated API client (slice 010, contracts/search-api.md). Route-local: the
 * search dialog and the `/search` page only (ESLint keeps it out of the shell and CMS blocks).
 */
import type { Schemas } from "@moc/api-client";
import { browserApi, serverApi } from "@/lib/api";

export type SearchPreview = Schemas["SearchPreview"];
export type SearchPage = Schemas["SearchPage"];
export type SearchResult = Schemas["SearchResult"];
export type SearchKind = SearchResult["kind"];
export type Locale = "en" | "hi";

export const KINDS: SearchKind[] = ["course", "lesson", "question", "path", "article"];
export const MIN_QUERY = 2;

/** `null` when the request failed or was aborted; callers keep what they showed. */
export async function searchPreview(q: string, locale: Locale, signal?: AbortSignal): Promise<SearchPreview | null> {
  try {
    const { data } = await browserApi().GET("/api/v1/search/", { params: { query: { q, locale } }, signal });
    return data ?? null;
  } catch {
    return null;
  }
}

/** Server render of the full results page (never cached: every query differs). */
export async function serverSearch(
  q: string,
  locale: Locale,
  kind?: SearchKind,
  page = 1,
): Promise<{ preview?: SearchPreview; page?: SearchPage } | null> {
  const api = serverApi({
    fetch: (request) => fetch(request, { signal: AbortSignal.timeout(3000), cache: "no-store" }),
  });
  try {
    if (kind) {
      const { data } = await api.GET("/api/v1/search/{kind}/", {
        params: { path: { kind }, query: { q, locale, page } },
      });
      return data ? { page: data } : null;
    }
    const { data } = await api.GET("/api/v1/search/", { params: { query: { q, locale } } });
    return data ? { preview: data } : null;
  } catch {
    return null;
  }
}
