import { type ApiClientOptions, createApiClient } from "@moc/api-client";

type Fetch = NonNullable<ApiClientOptions["fetch"]>;

const CLOSED = new Set(["ECONNRESET", "UND_ERR_SOCKET", "EPIPE"]);

/**
 * The API closes an idle connection, or recycles the process behind it, just as we reuse it: the request never got an
 * answer. A read is asked once more, on a new connection; every other failure stays as it is.
 */
export function retryClosed(ask: Fetch = (request) => fetch(request)): Fetch {
  return async (request) => {
    try {
      return await ask(request);
    } catch (error) {
      const code = ((error as Error).cause as { code?: string } | undefined)?.code;
      if (request.method !== "GET" || !code || !CLOSED.has(code)) throw error;
      return ask(request);
    }
  };
}

/**
 * The only way the web app talks to the backend (constitution I: one API, one generated client).
 * - Server (RSC, route handlers): straight to the API container (`API_INTERNAL_URL`).
 * - Browser: same origin — the router (Caddy) forwards /api/* to Django.
 */
export function serverApi(options: Pick<ApiClientOptions, "fetch"> = {}) {
  return createApiClient({
    baseUrl: process.env.API_INTERNAL_URL ?? "http://api:8000",
    fetch: retryClosed(options.fetch),
  });
}

export function browserApi() {
  return createApiClient({ baseUrl: "" });
}
