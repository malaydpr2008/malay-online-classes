/**
 * Vidya Setu, the institute service (slice 024): typed calls to /api/v1/setu/ (browser only, own pages only).
 * What a person may do comes from the API (`roles`, `gate`, `status`); nothing is decided here.
 */
import { createApiClient, type Schemas } from "@moc/api-client";
import { getConfig, readCookie } from "./auth";

export type Setu = Schemas["Setu"];
export type Place = Schemas["Place"];
export type Application = Schemas["Application"];
export type Institute = Schemas["Institute"];
export type Person = Schemas["Person"];
export type Invite = Schemas["Invite"];
export type NewInvite = Schemas["NewInvite"];
export type Invitation = Schemas["Invitation"];
export type InstituteRecord = Schemas["Record"];
export type Role = Schemas["InstituteRoleEnum"];

export const ROLES: readonly Role[] = ["head", "front_desk", "page_manager", "teacher"];
export const KINDS = ["coaching", "school", "college"] as const;

let client: ReturnType<typeof createApiClient> | null = null;
function api() {
  client ??= createApiClient({ csrfToken: () => readCookie("csrftoken") });
  return client;
}

/** `code`: why a rule said no ("last_head", "paused"…); `fields`: what is wrong with a form. */
export type Result<T> = { data?: T; status: number; code?: string; fields?: Record<string, string[]> };

type Answer<T> = { data?: T; error?: unknown; response: Response };

function result<T>({ data, error, response }: Answer<T>): Result<T> {
  const body = (error ?? {}) as Record<string, unknown>;
  const code = typeof body.code === "string" ? body.code : undefined;
  const fields = response.status === 400 && !code ? (body as Record<string, string[]>) : undefined;
  return { data: response.ok ? data : undefined, status: response.status, code, fields };
}

/** A failed connection is an answer too: status 0. */
async function ask<T>(call: () => Promise<Answer<T>>, write = false): Promise<Result<T>> {
  try {
    if (write) await getConfig(); // ensures the CSRF cookie
    return result(await call());
  } catch {
    return { status: 0 };
  }
}

export const getSetu = () => ask<Setu>(() => api().GET("/api/v1/setu/"));

// ── Applying ────────────────────────────────────────────────────────────────────────────────

export const getApplication = (slug: string) =>
  ask<Application>(() => api().GET("/api/v1/setu/applications/{slug}/", { params: { path: { slug } } }));

/** Plain fetch: the browser must set the multipart boundary itself. With `slug`: the same application, corrected. */
export async function sendApplication(form: FormData, slug?: string): Promise<Result<{ slug: string }>> {
  return ask<{ slug: string }>(async () => {
    const response = await fetch(`/api/v1/setu/applications/${slug ? `${slug}/` : ""}`, {
      method: slug ? "PUT" : "POST",
      body: form,
      credentials: "include",
      headers: { "X-CSRFToken": readCookie("csrftoken") ?? "" },
    });
    const body: unknown = await response.json().catch(() => undefined);
    return response.ok ? { data: body as { slug: string }, response } : { error: body, response };
  }, true);
}

// ── The head's code ─────────────────────────────────────────────────────────────────────────

export const sendCode = () => ask(() => api().POST("/api/v1/setu/code/"), true);
export const checkCode = (code: string) => ask(() => api().POST("/api/v1/setu/code/check/", { body: { code } }), true);

// ── Inside an institute ─────────────────────────────────────────────────────────────────────

export const getInstitute = (slug: string) =>
  ask<Institute>(() => api().GET("/api/v1/setu/institutes/{slug}/", { params: { path: { slug } } }));

export const changeDetails = (slug: string, body: Schemas["PatchedDetailsRequest"]) =>
  ask<Institute>(() => api().PATCH("/api/v1/setu/institutes/{slug}/", { params: { path: { slug } }, body }), true);

export const getPeople = (slug: string) =>
  ask<Person[]>(() => api().GET("/api/v1/setu/institutes/{slug}/people/", { params: { path: { slug } } }));

export const changeRoles = (slug: string, id: number, roles: Role[]) =>
  ask<Person>(
    () =>
      api().PATCH("/api/v1/setu/institutes/{slug}/people/{id}/", { params: { path: { slug, id } }, body: { roles } }),
    true,
  );

export const removePerson = (slug: string, id: number) =>
  ask(() => api().DELETE("/api/v1/setu/institutes/{slug}/people/{id}/", { params: { path: { slug, id } } }), true);

export const getInvites = (slug: string) =>
  ask<Invite[]>(() => api().GET("/api/v1/setu/institutes/{slug}/invites/", { params: { path: { slug } } }));

export const makeInvite = (slug: string, name: string, roles: Role[]) =>
  ask<NewInvite>(
    () => api().POST("/api/v1/setu/institutes/{slug}/invites/", { params: { path: { slug } }, body: { name, roles } }),
    true,
  );

export const withdrawInvite = (slug: string, id: number) =>
  ask(() => api().DELETE("/api/v1/setu/institutes/{slug}/invites/{id}/", { params: { path: { slug, id } } }), true);

export const getRecords = (slug: string) =>
  ask<InstituteRecord[]>(() => api().GET("/api/v1/setu/institutes/{slug}/records/", { params: { path: { slug } } }));

// ── The person with an invitation ───────────────────────────────────────────────────────────

export const getInvitation = (token: string) =>
  ask<Invitation>(() => api().GET("/api/v1/setu/invites/{token}/", { params: { path: { token } } }));

export const acceptInvitation = (token: string) =>
  ask<{ slug: string }>(() => api().POST("/api/v1/setu/invites/{token}/", { params: { path: { token } } }), true);
