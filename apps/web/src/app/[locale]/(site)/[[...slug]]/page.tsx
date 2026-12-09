import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CmsPageView } from "@/components/cms/CmsPageView";
import { ComingSoon } from "@/components/cms/ComingSoon";
import { findUpcomingRoute, UPCOMING_ROUTES, type UpcomingRoute } from "@/config/upcoming-routes";
import type { Locale } from "@/i18n/routing";
import { JsonLd } from "@/components/seo/JsonLd";
import { InstituteWhatsApp } from "@/components/institute/InstituteWhatsApp";
import { getPage, getPagePaths, getSiteChrome, pathFromSegments, type CmsPage } from "@/lib/cms";
import * as ld from "@/lib/jsonld";
import { resolveRedirect } from "@/lib/courses";
import { localeAlternates, pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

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
  return pageMetadata({
    locale,
    path,
    // the home page's SEO title stands alone; other pages get the "· Malay Online Classes" suffix
    title: page.seo.title,
    absoluteTitle: page.page_type === "home",
    description: page.seo.description,
    image: page.seo.image,
    translations: page.translations,
    fallback: page.fallback,
    contentLocale: page.content_locale,
    noindex: page.seo.noindex,
  });
}

/** The teachers of the institute page's instructor spotlight, for its structured data (slice 017). */
function teachersOf(page: CmsPage): { name: string; title: string }[] {
  const spotlight = page.body.find((block) => block.type === "instructor_spotlight");
  return spotlight?.type === "instructor_spotlight"
    ? spotlight.value.instructors.map((person) => ({ name: person.name, title: person.title }))
    : [];
}

/** CMS page → "coming soon" section linked from the shell → 404. */
export default async function CmsRoute({ params }: Props) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const path = pathFromSegments(slug);
  const page = await getPage(path, locale);
  if (page) {
    // structured data (slice 008): the organisation and site on home, breadcrumbs elsewhere
    const home = page.page_type === "home";
    const chrome = home ? await getSiteChrome(locale) : null;
    const tNav = await getTranslations({ locale, namespace: "nav" });
    return (
      <>
        <CmsPageView page={page} locale={locale} />
        <EditMark pageId={page.page_id} />
        {(page.page_type === "institute" || page.page_type === "institute_gallery") && (
          <InstituteWhatsApp href={page.institute?.whatsapp_href} />
        )}
        <JsonLd
          data={
            home
              ? [ld.organization(chrome?.settings), ld.website(locale)]
              : [
                  ...(page.page_type === "institute" && page.institute
                    ? [ld.educationalOrganization(page.institute, teachersOf(page), path, locale)]
                    : []),
                  ld.breadcrumbs(
                    [
                      { name: tNav("home"), path: "/" },
                      { name: page.title, path },
                    ],
                    locale,
                  ),
                ]
          }
        />
      </>
    );
  }

  const route = findUpcomingRoute(path);
  if (!route) {
    // renamed or moved pages keep their old URLs (slice 003 US6)
    const target = await resolveRedirect(path, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  return <ComingSoon section={await sectionLabel(locale, route)} />;
}
