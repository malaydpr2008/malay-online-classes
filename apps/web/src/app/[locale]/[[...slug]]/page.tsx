import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CmsPageView } from "@/components/cms/CmsPageView";
import { ComingSoon } from "@/components/cms/ComingSoon";
import { findUpcomingRoute, UPCOMING_ROUTES, type UpcomingRoute } from "@/config/upcoming-routes";
import type { Locale } from "@/i18n/routing";
import { getPage, getPagePaths, pathFromSegments } from "@/lib/cms";
import { resolveRedirect } from "@/lib/courses";
import { localeAlternates } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale; slug?: string[] }> };

// CMS pages (contracts/web-routes.md): static + on-demand revalidation (tag "cms"), 5-minute safety net.
// Paths published after the build render on their first request and are then cached.
export const revalidate = 300;
export const dynamicParams = true;

// Called once per locale from the [locale] layout's params. Every CMS path exists in both languages
// (a missing translation falls back to English).
export async function generateStaticParams() {
  const cmsPaths = (await getPagePaths()).map((page) => page.path);
  const upcoming = UPCOMING_ROUTES.map((route) => route.path);
  return [...new Set([...cmsPaths, ...upcoming])].map((path) => ({
    slug: path === "/" ? [] : path.slice(1).split("/"),
  }));
}

async function sectionLabel(locale: Locale, route: UpcomingRoute): Promise<string> {
  const t = await getTranslations({ locale, namespace: route.label.namespace });
  return t(route.label.key);
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, slug } = await params;
  const path = pathFromSegments(slug);
  const page = await getPage(path, locale);
  if (!page) {
    const route = findUpcomingRoute(path);
    return route ? { title: await sectionLabel(locale, route), alternates: localeAlternates(path, locale) } : {};
  }
  const image = page.seo.image;
  return {
    // the home page's SEO title stands alone; other pages get the "· Malay Online Classes" suffix
    title: page.page_type === "home" ? { absolute: page.seo.title } : page.seo.title,
    description: page.seo.description || undefined,
    alternates: localeAlternates(path, locale),
    robots: page.seo.noindex || page.fallback ? { index: false, follow: true } : undefined,
    openGraph: image ? { images: [{ url: image.src, width: image.width, height: image.height }] } : undefined,
  };
}

/** CMS page → "coming soon" section linked from the shell → 404. */
export default async function CmsRoute({ params }: Props) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const path = pathFromSegments(slug);
  const page = await getPage(path, locale);
  if (page) return <CmsPageView page={page} locale={locale} />;

  const route = findUpcomingRoute(path);
  if (!route) {
    // renamed or moved pages keep their old URLs (slice 003 US6)
    const target = await resolveRedirect(path, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  return <ComingSoon section={await sectionLabel(locale, route)} />;
}
