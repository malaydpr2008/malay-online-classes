import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { ContinueRow } from "@/components/courses/ContinueRow";
import { CatalogView } from "@/components/courses/views/CatalogView";
import type { Locale } from "@/i18n/routing";
import { catalogQuery, getCatalog, getCatalogRows, hasCatalogFilters, type SearchParams } from "@/lib/courses";
import { getSiteChrome } from "@/lib/cms";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale }>; searchParams: Promise<SearchParams> };

/**
 * /courses (US3, research R6): rows when no filter is set, otherwise a filtered grid. Renders per
 * request (it reads the URL query) over API data cached under the `cms` tag.
 */
export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "catalog" });
  const chrome = await getSiteChrome(locale);
  return pageMetadata({
    locale,
    path: "/courses",
    title: t("title"),
    description: t("intro"),
    image: chrome?.cards.courses,
    // filtered views are shareable but not separate pages for search engines
    noindex: hasCatalogFilters(await searchParams),
  });
}

export default async function CatalogPage({ params, searchParams }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const search = await searchParams;
  const filtered = hasCatalogFilters(search);
  const [catalog, rows] = await Promise.all([
    getCatalog(catalogQuery(search), locale),
    filtered ? null : getCatalogRows(locale),
  ]);

  return (
    <>
      <EditMark pageId={catalog?.page_id} />
      <CatalogView
        catalog={catalog}
        rows={rows}
        locale={locale}
        islands={{ continueRow: <ContinueRow id="continue-learning-catalog" /> }}
      />
    </>
  );
}
