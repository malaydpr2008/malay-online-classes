import { defineRouting } from "next-intl/routing";

export const LOCALE_COOKIE = "NEXT_LOCALE";
export const LOCALE_COOKIE_MAX_AGE = 60 * 60 * 24 * 365; // 1 year

export const routing = defineRouting({
  locales: ["en", "hi"],
  defaultLocale: "en",
  // English has no prefix; Hindi lives under /hi (contracts/web-routes.md)
  localePrefix: "as-needed",
  // Detection is handled in src/proxy.ts and only for the bare "/" — shared deep links never redirect.
  localeDetection: false,
  localeCookie: false,
  // hreflang alternates are emitted as <link> tags by our metadata helper instead
  alternateLinks: false,
});

export type Locale = (typeof routing.locales)[number];
