import type { Metadata } from "next";
import type { Locale } from "@/i18n/routing";

export const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:8080";

/** Canonical URL + hreflang alternates for a locale-less path such as "/courses" (FR-016). */
export function localeAlternates(path: string, locale: Locale): Metadata["alternates"] {
  const clean = path === "/" ? "" : path;
  const en = clean || "/";
  const hi = `/hi${clean}`;
  return {
    canonical: locale === "hi" ? hi : en,
    languages: { en, hi, "x-default": en },
  };
}
