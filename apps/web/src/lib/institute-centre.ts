import { cache } from "react";
import type { Schemas } from "@moc/api-client";
import { serverApi } from "@/lib/api";
import { cachedFetch } from "@/lib/cms";

export type Centre = Schemas["Centre"];

/**
 * Shreeji Tutorials' own centre while it is open, else null (also when the API can't be reached). Cached with the
 * `cms` tag like the page that draws the door: the owner's mark or clear expires both (slice 026c).
 */
export const getCentre = cache(async (): Promise<Centre | null> => {
  try {
    const { data } = await serverApi({ fetch: cachedFetch }).GET("/api/v1/setu/centre/");
    return data ?? null;
  } catch {
    return null;
  }
});
