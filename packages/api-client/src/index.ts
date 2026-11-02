/**
 * @moc/api-client — typed client for the Malay Online Classes API (web now, React Native later).
 * Paths and types come from the generated `schema.d.ts`; never call the API with untyped fetch.
 */
import createClient, { type ClientOptions } from "openapi-fetch";
import type { components, paths } from "./schema";

export type { components, paths };
export type Schemas = components["schemas"];
export type ServiceStatus = Schemas["ServiceStatus"];
export type CheckResult = Schemas["CheckResult"];

export interface ApiClientOptions {
  /** Origin of the API ("" = same origin in the browser; e.g. http://api:8000 on the server). */
  baseUrl?: string;
  headers?: Record<string, string>;
  fetch?: ClientOptions["fetch"];
}

export function createApiClient({ baseUrl = "", headers, fetch }: ApiClientOptions = {}) {
  return createClient<paths>({ baseUrl, headers, fetch });
}

export type ApiClient = ReturnType<typeof createApiClient>;
