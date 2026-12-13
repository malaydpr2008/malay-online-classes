/**
 * Old addresses of the institute service (formerly Vidya Setu, slices 024–026a) → their place under /institute (slice 026c,
 * specs/026c-shreeji-tutorials/contracts/addresses.md). Answered in the proxy with one 308, so printed slips, QR codes,
 * Telegram and email links already sent and bookmarks keep working. The one file that names the old addresses.
 */

const TTL_MS = 60_000;
const OLD = /^(\/hi)?\/(vidya-setu|setu|institutes)(\/.*)?$/;
const OWN_PAGES = new Set(["apply", "invite", "join", "my"]);

/** Where an old address now lives, or null. `centre` is the slug of Shreeji Tutorials' own centre, if any. */
export function setuTarget(pathname: string, centre: string | null = null): string | null {
  const match = OLD.exec(pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname);
  if (!match) return null;
  const [, hi = "", root, rest = ""] = match;
  const parts = rest.split("/").filter(Boolean);
  let target: string | null = null;
  if (root === "vidya-setu") {
    target = parts.length === 0 ? "/institute/for-institutes" : null;
  } else if (root === "setu") {
    if (parts.length === 0) target = "/institute/work";
    else if (OWN_PAGES.has(parts[0]!)) target = `/institute/${parts.join("/")}`;
    else target = `/institute/work/${parts.join("/")}`;
  } else if (parts.length === 1) {
    target = parts[0] === centre ? "/institute" : `/institute/${parts[0]}`;
  }
  return target === null ? null : `${hi}${target}`;
}

let cache: { at: number; slug: string | null } | null = null;
let pending: Promise<string | null> | null = null;

async function fetchCentre(apiUrl: string): Promise<string | null> {
  const response = await fetch(`${apiUrl}/api/v1/setu/centre/`, { signal: AbortSignal.timeout(1500) });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return ((await response.json()) as { slug: string }).slug;
}

/** The centre's slug, cached for a minute; the last known value (or none) when the API is down. */
export async function centreSlug(apiUrl = process.env.API_INTERNAL_URL ?? ""): Promise<string | null> {
  if (cache && Date.now() - cache.at < TTL_MS) return cache.slug;
  if (!apiUrl) return null;
  pending ??= fetchCentre(apiUrl)
    .then((slug) => {
      cache = { at: Date.now(), slug };
      return slug;
    })
    .catch(() => cache?.slug ?? null)
    .finally(() => {
      pending = null;
    });
  return pending;
}

/** The proxy's one call: where an old address now lives (the centre is looked up only for an old public page). */
export async function oldInstituteTarget(pathname: string): Promise<string | null> {
  if (!OLD.test(pathname)) return null;
  const centre = pathname.includes("/institutes/") ? await centreSlug() : null;
  return setuTarget(pathname, centre);
}
