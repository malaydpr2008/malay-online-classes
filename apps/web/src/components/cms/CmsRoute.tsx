import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { CmsPageView } from "@/components/cms/CmsPageView";
import { InstituteDoor } from "@/components/institute/InstituteDoor";
import { InstituteSectionBar } from "@/components/institute/InstituteSectionBar";
import { InstituteWhatsApp } from "@/components/institute/InstituteWhatsApp";
import { JsonLd } from "@/components/seo/JsonLd";
import { EditMark } from "@/components/shell/EditMark";
import type { Locale } from "@/i18n/routing";
import { getSiteChrome, type CmsPage } from "@/lib/cms";
import * as ld from "@/lib/jsonld";
import { pageMetadata } from "@/lib/seo";

/**
 * How a CMS page is drawn, shared by the catch-all route and `/institute/[slug]` (slice 026c: a CMS child of
 * `/institute` and an institute's public page share one address space; the CMS page wins).
 */
export function cmsMetadata(page: CmsPage, path: string, locale: Locale): Promise<Metadata> {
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

/** A CMS page with its staff link, WhatsApp button and structured data. */
export async function CmsRoute({ page, path, locale }: { page: CmsPage; path: string; locale: Locale }) {
  // structured data (slice 008): the organisation and site on home, breadcrumbs elsewhere
  const home = page.page_type === "home";
  const chrome = home ? await getSiteChrome(locale) : null;
  const tNav = await getTranslations({ locale, namespace: "nav" });
  const institute = page.page_type === "institute" || page.page_type === "institute_gallery";
  return (
    <>
      {institute && <InstituteSectionBar page={page} path={path} locale={locale} />}
      <CmsPageView
        page={page}
        locale={locale}
        afterFirst={page.page_type === "institute" ? <InstituteDoor locale={locale} /> : undefined}
      />
      <EditMark pageId={page.page_id} />
      {institute && (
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
