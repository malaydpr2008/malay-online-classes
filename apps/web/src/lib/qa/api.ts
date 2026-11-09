/**
 * The learner's own suggested questions through the generated API client (browser only;
 * specs/007-video-qa/contracts/qa-api.md). Route-local: never import this from the shell or from
 * CMS blocks (ESLint).
 */
import { createApiClient, type Schemas } from "@moc/api-client";
import { getConfig, readCookie } from "@/lib/auth";

export type Suggestion = Schemas["Suggestion"];
export type SuggestionPage = Schemas["SuggestionPage"];
export type SubjectChoice = Schemas["SubjectChoice"];
type Locale = "en" | "hi";

let client: ReturnType<typeof createApiClient> | null = null;
function api() {
  client ??= createApiClient({ csrfToken: () => readCookie("csrftoken") });
  return client;
}

export async function listSuggestions(locale: Locale, cursor?: string): Promise<SuggestionPage | null> {
  const { data } = await api().GET("/api/v1/me/question-suggestions/", {
    params: { query: { locale, cursor } },
  });
  return data ?? null;
}

export type SubmitResult =
  { ok: true; suggestion: Suggestion } | { ok: false; reason: "limit" | "invalid" | "failed"; fields?: string[] };

export async function submitSuggestion(
  locale: Locale,
  body: { title: string; details: string; subject: string; credit_consent: boolean },
): Promise<SubmitResult> {
  await getConfig(); // ensures the CSRF cookie
  try {
    const { data, error, response } = await api().POST("/api/v1/me/question-suggestions/", {
      params: { query: { locale } },
      body,
    });
    if (data) return { ok: true, suggestion: data };
    if (response.status === 429) return { ok: false, reason: "limit" };
    if (response.status === 400) {
      return { ok: false, reason: "invalid", fields: Object.keys((error as object | undefined) ?? {}) };
    }
  } catch {
    // network failure: the form keeps the text
  }
  return { ok: false, reason: "failed" };
}

export async function setCredit(locale: Locale, id: number, consent: boolean): Promise<Suggestion | null> {
  await getConfig();
  const { data } = await api().PATCH("/api/v1/me/question-suggestions/{suggestion_id}/", {
    params: { path: { suggestion_id: id }, query: { locale } },
    body: { credit_consent: consent },
  });
  return data ?? null;
}

export async function withdraw(locale: Locale, id: number): Promise<Suggestion | null> {
  await getConfig();
  const { data } = await api().POST("/api/v1/me/question-suggestions/{suggestion_id}/withdraw/", {
    params: { path: { suggestion_id: id }, query: { locale } },
  });
  return data ?? null;
}

export type QuestionCard = Schemas["QuestionCard"];

/** Answered Questions like a draft (slice 010 US4). POST: the draft never travels in a URL; not stored. */
export async function similarQuestions(locale: Locale, text: string, signal?: AbortSignal): Promise<QuestionCard[]> {
  try {
    const { data } = await api().POST("/api/v1/questions/similar/", { body: { text, locale }, signal });
    return data?.results ?? [];
  } catch {
    return []; // aborted or offline: suggestions are a help, never a blocker
  }
}
