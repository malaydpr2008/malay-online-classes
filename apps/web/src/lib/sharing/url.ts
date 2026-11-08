/** Share links (slice 008, research R5): one place builds every shared URL and message. */
import { fill } from "@/components/sharing/labels";

export type ShareChannel = "whatsapp" | "facebook" | "copy" | "native";

/** `utm_campaign`: the locale-less path without its leading slash (the same for en and hi). */
export function campaignOf(path: string): string {
  return path.replace(/^\/+/, "").replace(/\/+$/, "") || "home";
}

/**
 * The canonical URL plus `utm_source={channel}&utm_medium=share&utm_campaign={campaign}`, and
 * `t=<seconds>` when the video should start at a time (the player reads it, slice 004).
 */
export function shareUrl(canonical: string, channel: ShareChannel, campaign: string, startAt?: number): string {
  const url = new URL(canonical);
  url.search = "";
  url.hash = "";
  url.searchParams.set("utm_source", channel);
  url.searchParams.set("utm_medium", "share");
  url.searchParams.set("utm_campaign", campaign);
  if (startAt !== undefined && startAt > 0) url.searchParams.set("t", String(Math.floor(startAt)));
  return url.toString();
}

/** The localized message, e.g. "{title} — free course by Malay Online Classes {url}". */
export function shareText(template: string, title: string, url: string): string {
  return fill(template, { title, url });
}

export function whatsappHref(text: string): string {
  return `https://wa.me/?text=${encodeURIComponent(text)}`;
}

export function facebookHref(url: string): string {
  return `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`;
}

/** "754" seconds → "12:34"; over an hour → "1:02:03". */
export function formatTime(seconds: number): string {
  const total = Math.max(0, Math.floor(seconds));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = String(total % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${s}` : `${m}:${s}`;
}
