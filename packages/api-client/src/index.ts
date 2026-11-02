/**
 * @moc/api-client — typed clients for the Malay Online Classes API (web now, React Native later).
 * Paths and types come from generated files; never call the API with untyped fetch.
 *   createApiClient()  — our DRF API (schema.d.ts)
 *   createAuthClient() — allauth headless auth API (auth.d.ts)
 */
import createClient, { type ClientOptions, type Middleware } from "openapi-fetch";
import type { components as authComponents, paths as authPaths } from "./auth";
import type { components, paths } from "./schema";

export type { authComponents, authPaths, components, paths };
export type Schemas = components["schemas"];
export type ServiceStatus = Schemas["ServiceStatus"];
export type CheckResult = Schemas["CheckResult"];

export interface ApiClientOptions {
  /** Origin of the API ("" = same origin in the browser; e.g. http://api:8000 on the server). */
  baseUrl?: string;
  headers?: Record<string, string>;
  fetch?: ClientOptions["fetch"];
  /** Browser clients: read the CSRF token for unsafe requests (Django's `csrftoken` cookie). */
  csrfToken?: () => string | undefined;
}

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);

function csrfMiddleware(getToken: () => string | undefined): Middleware {
  return {
    onRequest({ request }) {
      if (!SAFE_METHODS.has(request.method)) {
        const token = getToken();
        if (token) request.headers.set("X-CSRFToken", token);
      }
      return request;
    },
  };
}

export function createApiClient({ baseUrl = "", headers, fetch, csrfToken }: ApiClientOptions = {}) {
  const client = createClient<paths>({ baseUrl, headers, fetch, credentials: "include" });
  if (csrfToken) client.use(csrfMiddleware(csrfToken));
  return client;
}

/** allauth headless. Web uses client "browser" (session cookie + CSRF); the RN app uses "app". */
export function createAuthClient({ baseUrl = "", headers, fetch, csrfToken }: ApiClientOptions = {}) {
  const client = createClient<authPaths>({ baseUrl, headers, fetch, credentials: "include" });
  if (csrfToken) client.use(csrfMiddleware(csrfToken));
  return client;
}

export type ApiClient = ReturnType<typeof createApiClient>;
export type AuthClient = ReturnType<typeof createAuthClient>;
