/**
 * Likes and discussions through the generated API client (browser only; contracts/engagement-api.md).
 * Route-local: never import this from the shell or from CMS blocks (ESLint, 006 research R1).
 */
import { createApiClient, type Schemas } from "@moc/api-client";

export type EngagementKind = "course" | "lesson";
export type Summary = Schemas["EngagementSummary"];
export type LikeState = Schemas["LikeState"];

function csrf(): string {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]*)/)?.[1] ?? "";
}

let client: ReturnType<typeof createApiClient> | null = null;
export function api() {
  client ??= createApiClient({ csrfToken: csrf });
  return client;
}

let csrfReady: Promise<unknown> | null = null;
/** Allauth's config endpoint sets the CSRF cookie. Needed once, before the first write. */
export function ensureCsrf(): Promise<unknown> {
  if (csrf()) return Promise.resolve();
  csrfReady ??= fetch("/_allauth/browser/v1/config", { credentials: "include" }).catch(() => null);
  return csrfReady;
}

/** Asked once per page load by the shell script (005 research R2). Resolves to the user, or null. */
export function session(): Promise<unknown> {
  const pending = (window as unknown as { mocSession?: Promise<unknown> }).mocSession;
  return pending ?? Promise.resolve(null);
}

const summaries = new Map<string, Promise<Summary | null>>();

/** The like button and the discussion share one request per page load. */
export function fetchSummary(kind: EngagementKind, key: string): Promise<Summary | null> {
  const id = `${kind}:${key}`;
  let pending = summaries.get(id);
  if (!pending) {
    pending = api()
      .GET("/api/v1/engagement/{kind}/{key}/", { params: { path: { kind, key } } })
      .then(({ data }) => data ?? null)
      .catch(() => null);
    summaries.set(id, pending);
  }
  return pending;
}

export async function setLiked(kind: EngagementKind, key: string, liked: boolean): Promise<LikeState | null> {
  await ensureCsrf();
  const params = { params: { path: { kind, key } } };
  try {
    const { data } = liked
      ? await api().PUT("/api/v1/me/likes/{kind}/{key}/", params)
      : await api().DELETE("/api/v1/me/likes/{kind}/{key}/", params);
    return data ?? null;
  } catch {
    return null;
  }
}
