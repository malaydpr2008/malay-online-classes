/**
 * Masterclass URLs (slice 004 FR-023) redirected in the proxy, before Next renders anything.
 *
 * Why not only `permanentRedirect()` in the page: Next 16 sends `Location` twice on an uncached
 * (ISR MISS) redirect, and Safari joins the two values into one broken URL. A proxy redirect has one
 * header. The page-level redirect stays as the fallback (a brand-new masterclass, first minute).
 */

const TTL_MS = 60_000;
const COURSE_PATH = /^(\/hi)?\/courses\/([a-z0-9-]+)(?:\/[a-z0-9-]+)?\/?$/;

let cache: { at: number; slugs: Set<string> } | null = null;
let pending: Promise<Set<string>> | null = null;

async function fetchSlugs(apiUrl: string): Promise<Set<string>> {
  const slugs = new Set<string>();
  for (let page = 1; page <= 10; page += 1) {
    const response = await fetch(`${apiUrl}/api/v1/courses/?format=masterclass&page=${page}`, {
      signal: AbortSignal.timeout(1500),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const body = (await response.json()) as { results: { slug: string }[]; next_page: number | null };
    body.results.forEach((course) => slugs.add(course.slug));
    if (!body.next_page) break;
  }
  return slugs;
}

/** Masterclass slugs, cached for a minute; the last known list (or none) when the API is down. */
export async function masterclassSlugs(apiUrl = process.env.API_INTERNAL_URL ?? ""): Promise<Set<string>> {
  if (cache && Date.now() - cache.at < TTL_MS) return cache.slugs;
  if (!apiUrl) return new Set();
  pending ??= fetchSlugs(apiUrl)
    .then((slugs) => {
      cache = { at: Date.now(), slugs };
      return slugs;
    })
    .catch(() => cache?.slugs ?? new Set<string>())
    .finally(() => {
      pending = null;
    });
  return pending;
}

/** `/hi/masterclass/{slug}` for a masterclass course or lesson URL; null otherwise. */
export async function masterclassTarget(pathname: string): Promise<string | null> {
  const match = COURSE_PATH.exec(pathname);
  if (!match?.[2]) return null;
  const slugs = await masterclassSlugs();
  return slugs.has(match[2]) ? `${match[1] ?? ""}/masterclass/${match[2]}` : null;
}

/** Tests only. */
export function resetMasterclassCache() {
  cache = null;
  pending = null;
}
