import "server-only";
import { serverApi } from "@/lib/api";

/**
 * The shared sign-in (slice 026g): an auth page whose `next` is the provider's authorize address is
 * part of another site's sign-in. It then shows that site's name and hides the site's menus.
 */
export const AUTHORIZE_PATH = "/identity/o/authorize";

export type SiteInfo = { id: string; name: string; url: string };

/** The `client_id` of an authorize address in `next`, or null for any other `next`. */
export function siteClientId(next: string | string[] | undefined): string | null {
  const value = Array.isArray(next) ? next[0] : next;
  if (!value || !value.startsWith(`${AUTHORIZE_PATH}?`)) return null;
  try {
    return new URL(value, "http://same.origin").searchParams.get("client_id");
  } catch {
    return null;
  }
}

/** The site's name for the plain screen; null for an unknown site (the provider then refuses it). */
export async function getSite(clientId: string): Promise<SiteInfo | null> {
  try {
    const { data } = await serverApi().GET("/api/v1/auth/sites/{client_id}/", {
      params: { path: { client_id: clientId } },
    });
    return data ?? null;
  } catch {
    return null;
  }
}
