import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import type { Locale } from "@/i18n/routing";

export const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:8080";

/** Search engines may index this build (slice 008, R9): production, CI and the validation tunnel only. */
export const INDEXABLE = process.env.SEO_INDEXABLE === "true";

const FB_APP_ID = process.env.NEXT_PUBLIC_FB_APP_ID ?? "";

/** The locale-prefixed path: English has no prefix (`/courses`), Hindi gets `/hi` (`/hi/courses`). */
export function localePath(path: string, locale: Locale): string {
  const clean = path === "/" ? "" : path;
  return locale === "hi" ? `/hi${clean}` : clean || "/";
}

export function absoluteUrl(path: string): string {
  return path.startsWith("http") ? path : `${SITE_URL}${path}`;
}

type Translations = readonly { locale: string }[] | readonly string[];

function localesOf(translations: Translations | undefined): Set<string> {
  if (!translations) return new Set(["en", "hi"]); // listing routes exist in both languages
  return new Set(translations.map((item) => (typeof item === "string" ? item : item.locale)));
}

/**
 * Canonical URL + hreflang alternates for a locale-less path such as "/courses" (FR-016, 008 R10).
 * Alternates appear only when both language versions exist (`translations` from the API; omitted
 * means both, as on listing routes). A fallback page (the content exists only in the other language,
 * either way since slice 018d) is canonical to that language's URL and has no alternates. Canonical
 * URLs never carry a query string.
 */
export function localeAlternates(
  path: string,
  locale: Locale,
  translations?: Translations,
  fallback = false,
  contentLocale: Locale = "en",
): Metadata["alternates"] {
  const en = localePath(path, "en");
  if (fallback) return { canonical: localePath(path, contentLocale) };
  const hi = localePath(path, "hi");
  const canonical = locale === "hi" ? hi : en;
  const locales = localesOf(translations);
  if (!(locales.has("en") && locales.has("hi"))) return { canonical };
  return { canonical, languages: { en, hi, "x-default": en } };
}

export type SeoImage = { src: string; width: number; height: number; alt?: string };

export type PageSeo = {
  locale: Locale;
  /** locale-less path, e.g. "/courses/algebra-basics" */
  path: string;
  title: string;
  /** the home page's title stands alone (no "· Malay Online Classes" suffix) */
  absoluteTitle?: boolean;
  description?: string | null;
  image?: SeoImage | null;
  /** `video.other` on video lessons, masterclasses and Questions */
  type?: "website" | "video.other";
  translations?: Translations;
  fallback?: boolean;
  /** with `fallback`: the language the content exists in (canonical URL); English unless given */
  contentLocale?: Locale;
  noindex?: boolean;
};

/**
 * Complete head metadata for a public page (contracts/sharing-api.md § Page head contract).
 * Next replaces the layout's `openGraph` instead of merging it, so every field is set here.
 */
export async function pageMetadata(seo: PageSeo): Promise<Metadata> {
  const common = await getTranslations({ locale: seo.locale, namespace: "common" });
  const t = await getTranslations({ locale: seo.locale, namespace: "seo" });
  const siteName = common("siteName");
  const description = seo.description?.trim() || t("siteDescription");
  const alternates = localeAlternates(seo.path, seo.locale, seo.translations, seo.fallback, seo.contentLocale);
  const url = (alternates?.canonical as string) ?? localePath(seo.path, seo.locale);
  const other = seo.locale === "hi" ? "en_IN" : "hi_IN";
  const images = seo.image
    ? [{ url: seo.image.src, width: seo.image.width, height: seo.image.height, alt: seo.image.alt || seo.title }]
    : undefined;
  return {
    title: seo.absoluteTitle ? { absolute: seo.title } : seo.title,
    description,
    alternates,
    robots: seo.noindex || seo.fallback ? { index: false, follow: true } : undefined,
    openGraph: {
      title: seo.title,
      description,
      url,
      siteName,
      type: seo.type ?? "website",
      locale: seo.locale === "hi" ? "hi_IN" : "en_IN",
      alternateLocale: alternates?.languages ? [other] : undefined,
      images,
    },
    twitter: { card: "summary_large_image", title: seo.title, description, images: images?.map((i) => i.url) },
    other: FB_APP_ID ? { "fb:app_id": FB_APP_ID } : undefined,
  };
}
