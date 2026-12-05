/**
 * Likes and discussions through the generated API client (browser only; contracts/engagement-api.md).
 * Route-local: never import this from the shell or from CMS blocks (ESLint, 006 research R1).
 */
import { createApiClient, type Schemas } from "@moc/api-client";

export type EngagementKind = "course" | "lesson" | "question" | "article";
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

export type CommentData = Schemas["Comment"];
export type CommentPage = Schemas["CommentPage"];
export type ReplyPage = Schemas["ReplyPage"];
export type ReportReason = Schemas["ReportReasonEnum"];

/** What a refused write says: the HTTP status, and the API's stable code when it sent one. */
export type Problem = { status: number; code?: string };
type Written = { comment: CommentData } | { problem: Problem };

function problemOf(error: unknown, response: Response | undefined): Problem {
  const code = (error as { code?: unknown } | undefined)?.code;
  return { status: response?.status ?? 0, code: typeof code === "string" ? code : undefined };
}

const primed = new Map<string, Promise<CommentPage | null>>();

/** Starts the first page while the discussion's code downloads, rather than after it (SC-007). */
export function primeComments(kind: EngagementKind, key: string): void {
  const id = `${kind}:${key}`;
  if (!primed.has(id)) primed.set(id, requestComments(kind, key));
}

/** The first page may already be on its way; it is used once, so Retry asks again. */
export function fetchComments(kind: EngagementKind, key: string, cursor?: string): Promise<CommentPage | null> {
  const id = `${kind}:${key}`;
  const waiting = cursor ? undefined : primed.get(id);
  if (waiting) {
    primed.delete(id);
    return waiting;
  }
  return requestComments(kind, key, cursor);
}

async function requestComments(kind: EngagementKind, key: string, cursor?: string): Promise<CommentPage | null> {
  try {
    const { data } = await api().GET("/api/v1/engagement/{kind}/{key}/comments/", {
      params: { path: { kind, key }, query: cursor ? { cursor } : {} },
    });
    return data ?? null;
  } catch {
    return null;
  }
}

export async function fetchThread(id: number): Promise<CommentData | null> {
  try {
    const { data } = await api().GET("/api/v1/comments/{comment_id}/", { params: { path: { comment_id: id } } });
    return data ?? null;
  } catch {
    return null;
  }
}

export async function fetchReplies(id: number, cursor?: string): Promise<ReplyPage | null> {
  try {
    const { data } = await api().GET("/api/v1/comments/{comment_id}/replies/", {
      params: { path: { comment_id: id }, query: cursor ? { cursor } : {} },
    });
    return data ?? null;
  } catch {
    return null;
  }
}

export async function postComment(kind: EngagementKind, key: string, text: string, parent?: number): Promise<Written> {
  await ensureCsrf();
  try {
    const { data, error, response } = await api().POST("/api/v1/engagement/{kind}/{key}/comments/", {
      params: { path: { kind, key } },
      body: { text, parent: parent ?? null },
    });
    return data ? { comment: data } : { problem: problemOf(error, response) };
  } catch {
    return { problem: { status: 0 } };
  }
}

export async function editComment(id: number, text: string): Promise<Written> {
  await ensureCsrf();
  try {
    const { data, error, response } = await api().PATCH("/api/v1/comments/{comment_id}/", {
      params: { path: { comment_id: id } },
      body: { text },
    });
    return data ? { comment: data } : { problem: problemOf(error, response) };
  } catch {
    return { problem: { status: 0 } };
  }
}

export async function deleteComment(id: number): Promise<boolean> {
  await ensureCsrf();
  try {
    const { response } = await api().DELETE("/api/v1/comments/{comment_id}/", {
      params: { path: { comment_id: id } },
    });
    return response.ok;
  } catch {
    return false;
  }
}

export async function reportComment(id: number, reason: ReportReason, note: string): Promise<boolean> {
  await ensureCsrf();
  try {
    const { response } = await api().POST("/api/v1/comments/{comment_id}/report/", {
      params: { path: { comment_id: id } },
      body: { reason, note },
    });
    return response.ok;
  } catch {
    return false;
  }
}

async function staffCall(
  call: () => Promise<{ data?: CommentData; error?: unknown; response: Response }>,
): Promise<Written> {
  await ensureCsrf();
  try {
    const { data, error, response } = await call();
    return data ? { comment: data } : { problem: problemOf(error, response) };
  } catch {
    return { problem: { status: 0 } };
  }
}

export function setPinned(id: number, pinned: boolean): Promise<Written> {
  const params = { params: { path: { comment_id: id } } };
  return staffCall(() =>
    pinned
      ? api().PUT("/api/v1/comments/{comment_id}/pin/", params)
      : api().DELETE("/api/v1/comments/{comment_id}/pin/", params),
  );
}

export function setAnswer(id: number, marked: boolean): Promise<Written> {
  const params = { params: { path: { comment_id: id } } };
  return staffCall(() =>
    marked
      ? api().PUT("/api/v1/comments/{comment_id}/instructor-answer/", params)
      : api().DELETE("/api/v1/comments/{comment_id}/instructor-answer/", params),
  );
}

/** Null when done, otherwise what went wrong. */
export async function hideComment(id: number): Promise<Problem | null> {
  await ensureCsrf();
  try {
    const { error, response } = await api().POST("/api/v1/comments/{comment_id}/hide/", {
      params: { path: { comment_id: id } },
    });
    return response.ok ? null : problemOf(error, response);
  } catch {
    return { status: 0 };
  }
}
