import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CmsPageView } from "@/components/cms/CmsPageView";
import { JsonLd } from "@/components/seo/JsonLd";
import type { Locale } from "@/i18n/routing";
import { getPage } from "@/lib/cms";
import * as ld from "@/lib/jsonld";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale }> };

const PATH = "/donate";

// The Donate page (slice 009 research R1): one CMS page (`DonatePage`) on its own route, so the
// "I donated" form (/donate/tell-us) stays off the CMS catch-all route. ISR like other CMS pages.
export const revalidate = 300;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const page = await getPage(PATH, locale);
  if (!page) return {};
  return pageMetadata({
    locale,
    path: PATH,
    title: page.seo.title,
    description: page.seo.description,
    image: page.seo.image,
    translations: page.translations,
    fallback: page.fallback,
    noindex: page.seo.noindex,
  });
}

export default async function DonateRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const page = await getPage(PATH, locale);
  if (!page) notFound();
  const tNav = await getTranslations({ locale, namespace: "nav" });
  return (
    <>
      <CmsPageView page={page} locale={locale} />
      <EditMark pageId={page.page_id} />
      <JsonLd
        data={[
          ld.breadcrumbs(
            [
              { name: tNav("home"), path: "/" },
              { name: page.title, path: PATH },
            ],
            locale,
          ),
        ]}
      />
    </>
  );
}
