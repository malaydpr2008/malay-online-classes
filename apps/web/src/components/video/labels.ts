import type messages from "../../../messages/en.json";

/** The `video.*` messages, passed as props to the route-local player (CLAUDE.md: labels as props). */
export type VideoLabels = (typeof messages)["video"];

/**
 * Placeholders of the `video.*` messages. Messages are precompiled at build time, so the server can't
 * read them back; tests/unit/video-labels.test.ts keeps this list equal to messages/en.json.
 */
export const VIDEO_PLACEHOLDERS: Partial<Record<keyof VideoLabels, readonly string[]>> = {
  player: ["title"],
  playVideo: ["title"],
  seekValue: ["current", "total"],
  speedValue: ["rate"],
  qualityValue: ["height"],
  markerAt: ["label", "time"],
  playFrom: ["time"],
  duration: ["time"],
  announceSpeed: ["rate"],
  announceCaptions: ["language"],
  announceVolume: ["percent"],
  announceSeek: ["time"],
};

/** `{name}` placeholders, as next-intl writes them (no plurals/selects needed in the player). */
export function fmt(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (match, key: string) => (key in values ? String(values[key]) : match));
}
