/**
 * Typed calls to our self-service API (/api/v1/me/…) for account pages (browser only).
 */
import { createApiClient, type Schemas } from "@moc/api-client";
import { getConfig, readCookie } from "./auth";

export type Me = Schemas["Me"];

let client: ReturnType<typeof createApiClient> | null = null;
function api() {
  client ??= createApiClient({ csrfToken: () => readCookie("csrftoken") });
  return client;
}

export type FieldErrors = Record<string, string[]>;

export async function getMe(): Promise<Me | null> {
  const { data, response } = await api().GET("/api/v1/me/");
  return response.ok && data ? data : null;
}

export async function updateMe(
  body: Partial<Pick<Me, "full_name" | "phone" | "preferred_language" | "bio">>,
): Promise<{ me?: Me; errors?: FieldErrors }> {
  await getConfig(); // ensures the CSRF cookie
  const { data, error } = await api().PATCH("/api/v1/me/", { body });
  return data ? { me: data } : { errors: (error as FieldErrors) ?? { detail: ["error"] } };
}

/** The member's answer to a gentle prompt (slice 019): "Later" on the phone card (final) or the details note. */
async function answerPrompt(prompt: "phone_later" | "details_note"): Promise<boolean> {
  await getConfig(); // ensures the CSRF cookie
  const { response } = await api().POST("/api/v1/me/prompts/", { body: { prompt } });
  return response.ok;
}

export const laterPhone = () => answerPrompt("phone_later");
export const dismissDetailsNote = () => answerPrompt("details_note");

// ── More about you (slice 019 US2) ───────────────────────────────────────────────────────────

export type Profile = Schemas["Profile"];
export type ProfileQuestion = Schemas["ProfileQuestion"];
/** Text, or the keys of the chosen choices; null / "" / [] clears the answer. */
export type Answer = string | string[] | null;

/** The active questions worded in `lang` (blank Hindi falls back to English) and the member's answers. */
export async function getProfile(lang: "en" | "hi"): Promise<Profile | null> {
  const { data, response } = await api().GET("/api/v1/me/profile/", { params: { query: { lang } } });
  return response.ok && data ? data : null;
}

/** Saves only the keys sent; refusals come back by question key and then nothing is saved. */
export async function saveProfile(
  answers: Record<string, Answer>,
  lang: "en" | "hi",
): Promise<{ profile?: Profile; errors?: FieldErrors }> {
  await getConfig(); // ensures the CSRF cookie
  const { data, error, response } = await api().PUT("/api/v1/me/profile/", {
    params: { query: { lang } },
    body: { answers },
  });
  if (data) return { profile: data };
  if (response.status === 400) return { errors: (error as { answers?: FieldErrors })?.answers ?? {} };
  return {};
}

export async function uploadAvatar(file: File): Promise<{ me?: Me; status: number }> {
  await getConfig();
  const form = new FormData();
  form.append("file", file);
  // plain fetch: the browser must set the multipart boundary itself (no JSON content type)
  const response = await fetch("/api/v1/me/avatar/", {
    method: "PUT",
    body: form,
    credentials: "include",
    headers: { "X-CSRFToken": readCookie("csrftoken") ?? "" },
  });
  return { me: response.ok ? ((await response.json()) as Me) : undefined, status: response.status };
}

export async function deleteAvatar(): Promise<boolean> {
  await getConfig();
  const { response } = await api().DELETE("/api/v1/me/avatar/");
  return response.status === 204;
}

// ── Telegram (slice 020) ────────────────────────────────────────────────────────────────────

export type TelegramState = Schemas["TelegramState"];
export type TelegramLink = Schemas["TelegramCode"];

/** The member's connection; "unavailable" when Telegram is not offered to them, null when the call failed. */
export async function getTelegram(): Promise<TelegramState | "unavailable" | null> {
  try {
    const { data, response } = await api().GET("/api/v1/me/telegram/");
    if (response.status === 404) return "unavailable";
    return response.ok && data ? data : null;
  } catch {
    return null; // offline for a moment while the page polls
  }
}

/** A link that opens our bot; works once, until `expires_at`. The member has ticked the consent. */
export async function newTelegramLink(): Promise<{ link?: TelegramLink; status: number }> {
  await getConfig(); // ensures the CSRF cookie
  const { data, response } = await api().POST("/api/v1/me/telegram/code/", { body: { consent: true } });
  return { link: data, status: response.status };
}

export async function setTelegramUpdates(updates: boolean): Promise<TelegramState | null> {
  await getConfig();
  const { data } = await api().PATCH("/api/v1/me/telegram/", { body: { updates } });
  return data ?? null;
}

export type TelegramGroup = Schemas["TelegramGroup"];

/** The groups and channels this member may join, or null when the call failed. */
export async function telegramGroups(): Promise<TelegramGroup[] | null> {
  try {
    const { data } = await api().GET("/api/v1/me/telegram/groups/");
    return data ?? null;
  } catch {
    return null;
  }
}

export async function disconnectTelegram(): Promise<boolean> {
  await getConfig();
  const { response } = await api().DELETE("/api/v1/me/telegram/");
  return response.status === 204;
}

// ── privacy (US5) ───────────────────────────────────────────────────────────────────────────

export type ConsentRecord = Schemas["ConsentRecord"];
export type DataExport = Schemas["DataExport"];

export async function listConsents(): Promise<ConsentRecord[]> {
  const { data } = await api().GET("/api/v1/me/consents/");
  return data ?? [];
}

export async function requestExport(): Promise<{ export?: DataExport; status: number }> {
  await getConfig();
  const { data, response } = await api().POST("/api/v1/me/export/");
  return { export: data, status: response.status };
}

export async function getExport(id: string): Promise<DataExport | null> {
  const { data } = await api().GET("/api/v1/me/export/{id}/", { params: { path: { id } } });
  return data ?? null;
}

/** 202 scheduled · 403 {code: "reauthentication_required"} · 409 staff */
export async function requestDeletion(): Promise<{ status: number; scheduledFor?: string; code?: string }> {
  await getConfig();
  const { data, error, response } = await api().POST("/api/v1/me/deletion/");
  return {
    status: response.status,
    scheduledFor: data?.deletion_scheduled_for,
    code: (error as { code?: string } | undefined)?.code,
  };
}
