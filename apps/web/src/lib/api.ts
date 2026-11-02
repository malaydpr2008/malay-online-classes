import { type ApiClientOptions, createApiClient } from "@moc/api-client";

/**
 * The only way the web app talks to the backend (constitution I: one API, one generated client).
 * - Server (RSC, route handlers): straight to the API container (`API_INTERNAL_URL`).
 * - Browser: same origin — the router (Caddy) forwards /api/* to Django.
 */
export function serverApi(options: Pick<ApiClientOptions, "fetch"> = {}) {
  return createApiClient({ baseUrl: process.env.API_INTERNAL_URL ?? "http://api:8000", ...options });
}

export function browserApi() {
  return createApiClient({ baseUrl: "" });
}
