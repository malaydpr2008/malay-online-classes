import "server-only";
import { getTranslations } from "next-intl/server";
import en from "../../../messages/en.json";
import { type VideoLabels, VIDEO_PLACEHOLDERS } from "./labels";

/**
 * The `video.*` strings for the route-local player, resolved on the server. Messages are
 * precompiled (next.config.ts), so placeholders are passed back in as `{name}` and filled in by the
 * player's `fmt()` with runtime values (titles, times).
 */
export async function videoLabels(): Promise<VideoLabels> {
  const t = await getTranslations("video");
  const keys = Object.keys(en.video) as (keyof VideoLabels)[];
  return Object.fromEntries(
    keys.map((key) => {
      const names: readonly string[] = VIDEO_PLACEHOLDERS[key] ?? [];
      return [key, t(key, Object.fromEntries(names.map((name) => [name, `{${name}}`])))];
    }),
  ) as VideoLabels;
}
