/**
 * Refreshes every page once after a deploy.
 *
 * The image is built without an API, so pages that need one (`/donate`, `/blog`) are baked into it as
 * "not found". Next serves that copy until something expires it, so right after a deploy visitors got
 * a 404. When the API answers, we send ourselves the signal the CMS sends on publish.
 */
const QUICK_TRIES = 40; // this server itself isn't listening yet at the first one: look again soon
const QUICK_WAIT_MS = 250;
const TRIES = QUICK_TRIES + 60;
const WAIT_MS = 5000;
const TIMEOUT_MS = 5000;

type Options = { fetcher?: typeof fetch; wait?: (ms: number) => Promise<void> };

const pause = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/** True when the pages were refreshed; false without the secret (builds, local runs) or after 5 minutes. */
export async function refreshOnStart({ fetcher = fetch, wait = pause }: Options = {}): Promise<boolean> {
  const secret = process.env.CMS_REVALIDATE_SECRET;
  if (!secret) return false;
  const api = process.env.API_INTERNAL_URL ?? "http://api:8000";
  const own = `http://127.0.0.1:${process.env.PORT ?? "3000"}/cms-revalidate`;
  for (let attempt = 0; attempt < TRIES; attempt += 1) {
    if (attempt > 0) await wait(attempt <= QUICK_TRIES ? QUICK_WAIT_MS : WAIT_MS);
    try {
      const live = await fetcher(`${api}/api/v1/health/live/`, {
        cache: "no-store",
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
      if (!live.ok) continue;
      const done = await fetcher(own, {
        method: "POST",
        headers: { "X-Revalidate-Secret": secret },
        cache: "no-store",
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
      if (done.ok) return true;
    } catch {
      // the API or this server isn't up yet: try again
    }
  }
  console.error("pages were not refreshed after the start: the API didn't answer");
  return false;
}
