import type { Schemas } from "@moc/api-client";
import type { Locale } from "@/i18n/routing";
import { serverApi } from "@/lib/api";

/**
 * Typed CMS reads (specs/002-cms-core-home/contracts/cms-api.md, research R7/R8).
 * - Every read is cached by Next with the tag `cms` (expired by POST /cms-revalidate on publish) and
 *   refreshed at least every 5 minutes as a safety net.
 * - `next build` may run without an API (Docker image, CI web job): reads then fail soft, so pages
 *   render on their first request instead. At runtime errors throw, so ISR keeps the last good page.
 */
export type CmsPage = Schemas["CmsPage"];
export type PageBlock = Schemas["PageBodyBlock"];
export type SiteChrome = Schemas["SiteChrome"];
export type CmsLinkData = Schemas["Link"];
export type CmsImage = Schemas["Image"];

export const CMS_TAG = "cms";
export const CMS_REVALIDATE_SECONDS = 300;
const TIMEOUT_MS = 3000;

export function isBuildPhase(): boolean {
  return process.env.NEXT_PHASE === "phase-production-build";
}

export function cachedFetch(request: Request): Promise<Response> {
  return fetch(request, {
    signal: AbortSignal.timeout(TIMEOUT_MS),
    next: { tags: [CMS_TAG], revalidate: CMS_REVALIDATE_SECONDS },
  });
}

function uncachedFetch(request: Request): Promise<Response> {
  return fetch(request, { signal: AbortSignal.timeout(TIMEOUT_MS), cache: "no-store" });
}

/** Reads that time out during `next build` are tried this many times in all (019 validation, § Budgets). */
const BUILD_ATTEMPTS = 3;

const timedOut = (error: unknown) => (error as { name?: string } | null)?.name === "TimeoutError";

/**
 * At build time a failed read gives `fallback`, so a build without an API works. A read that only timed out is
 * tried again first: the API is there, and the fallback would be prerendered (a live page saved as a 404). No API
 * at all refuses the connection, which is not a timeout, so such builds stay fast.
 */
export async function softAtBuild<T>(read: () => Promise<T>, fallback: T): Promise<T> {
  for (let attempt = 1; ; attempt += 1) {
    try {
      return await read();
    } catch (error) {
      if (!isBuildPhase()) throw error;
      if (attempt >= BUILD_ATTEMPTS || !timedOut(error)) return fallback;
    }
  }
}

/** The page at a canonical path (`/`, `/about`) in a language; null when there is none. */
export function getPage(path: string, locale: Locale): Promise<CmsPage | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/cms/pages/resolve/", {
      params: { query: { path, locale } },
    });
    // 400: not a CMS path at all (e.g. /favicon.ico, file names): a 404, not a server error
    if (response.status === 404 || response.status === 400) return null;
    if (!data) throw new Error(`CMS: resolving ${path} failed (HTTP ${response.status})`);
    return data;
  }, null);
}

/** Published page paths (for static params); empty when the API is unreachable at build time. */
export function getPagePaths(): Promise<Schemas["PagePath"][]> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/cms/pages/paths/");
    if (!data) throw new Error(`CMS: listing paths failed (HTTP ${response.status})`);
    return data;
  }, []);
}

/** Header navigation, footer, active announcement and settings; null → the shell's built-in chrome. */
export function getSiteChrome(locale: Locale): Promise<SiteChrome | null> {
  return softAtBuild(async () => {
    const { data, response } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/cms/site/", {
      params: { query: { locale } },
    });
    if (!data) throw new Error(`CMS: site chrome failed (HTTP ${response.status})`);
    return data;
  }, null);
}

/** An unsaved draft from the admin's preview; null when the token is invalid or expired. Never cached. */
export type PreviewPayload = Schemas["PreviewPayload"];
export type PreviewResult = { ok: true; payload: PreviewPayload } | { ok: false; reason: "expired" | "unavailable" };

/** A draft from the content admin's preview (slice 018d US3: every page type). An old or forged token
 * answers "expired"; anything else that fails, "unavailable" (contracts/web.md). */
export async function getPreview(contentType: string, token: string): Promise<PreviewResult> {
  try {
    const { data, response } = await serverApi({ fetch: uncachedFetch }).GET("/api/v1/cms/preview/", {
      params: { query: { content_type: contentType, token } },
    });
    if (response.status === 404) return { ok: false, reason: "expired" };
    if (!data) return { ok: false, reason: "unavailable" };
    return { ok: true, payload: data };
  } catch {
    return { ok: false, reason: "unavailable" };
  }
}

export type SavedBlockPreview = Schemas["SavedBlockPreview"];

/** A saved block from the content admin's preview (slice 018a); null when the token expired. */
export async function getSavedBlockPreview(token: string): Promise<SavedBlockPreview | null> {
  const { data, response } = await serverApi({ fetch: uncachedFetch }).GET("/api/v1/cms/saved-block-preview/", {
    params: { query: { token } },
  });
  if (response.status === 404) return null;
  if (!data) throw new Error(`CMS: saved block preview failed (HTTP ${response.status})`);
  return data;
}

/** Path segments → canonical path ("/" for the home page). */
export function pathFromSegments(segments: string[] | undefined): string {
  return segments?.length ? `/${segments.map(decodeURIComponent).join("/")}` : "/";
}
