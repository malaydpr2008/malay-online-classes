/**
 * Share counting (slice 008 US4, research R6). Route-local: only the share island imports it.
 * One anonymous event per completed share; failures are ignored, a share never waits for it.
 */
import { createApiClient, type Schemas } from "@moc/api-client";

export type ShareEventBody = Schemas["ShareEventCreateRequest"];

function csrf(): string {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]*)/)?.[1] ?? "";
}

let client: ReturnType<typeof createApiClient> | null = null;

function api() {
  // keepalive: the request survives the page going to WhatsApp or Facebook in the same tab
  client ??= createApiClient({
    csrfToken: csrf,
    fetch: (request: Request) => fetch(new Request(request, { keepalive: true })),
  });
  return client;
}

export function recordShare(body: ShareEventBody): void {
  try {
    void api()
      .POST("/api/v1/share-events/", { body })
      .catch(() => undefined);
  } catch {
    // never let counting affect the share
  }
}
