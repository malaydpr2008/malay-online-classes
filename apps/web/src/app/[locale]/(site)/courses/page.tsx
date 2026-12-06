import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CatalogBrowser } from "@/components/courses/CatalogBrowser";
import { ContinueRow } from "@/components/courses/ContinueRow";
import { CourseCard } from "@/components/courses/CourseCard";
import { PathCard } from "@/components/courses/PathCard";
import { Link } from "@/i18n/navigation";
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

function Row({
  title,
  href,
  linkLabel,
  children,
}: {
  title: string;
  href?: string;
  linkLabel?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="mt-10" aria-label={title}>
      <div className="mb-4 flex items-baseline justify-between gap-4">
        <h2 className="text-2xl font-bold tracking-heading text-text">{title}</h2>
        {href && linkLabel && (
          <Link href={href} className="text-sm font-semibold text-text underline underline-offset-4">
            {linkLabel}
          </Link>
        )}
      </div>
      <ul className="-mx-4 flex snap-x snap-mandatory gap-4 overflow-x-auto px-4 pb-2 sm:mx-0 sm:grid sm:grid-cols-2 sm:overflow-visible sm:px-0 lg:grid-cols-3">
        {children}
      </ul>
    </section>
  );
}

export default async function CatalogPage({ params, searchParams }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const search = await searchParams;
  const t = await getTranslations("catalog");
  const filtered = hasCatalogFilters(search);
  const [catalog, rows] = await Promise.all([
    getCatalog(catalogQuery(search), locale),
    filtered ? null : getCatalogRows(locale),
  ]);
  const item = "w-72 shrink-0 snap-start sm:w-auto";

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <EditMark pageId={catalog?.page_id} />
      <header className="mb-8 max-w-3xl">
        <h1 className="text-4xl font-extrabold tracking-heading text-text md:text-5xl">{t("title")}</h1>
        <p className="mt-3 text-lg text-muted">{t("intro")}</p>
      </header>
      <CatalogBrowser
        data={catalog}
        basePath="/courses"
        formAction={locale === "hi" ? "/hi/courses" : "/courses"}
        showResults={!rows}
      >
        {rows && (
          <div className="continue-frame mb-10">
            <ContinueRow id="continue-learning-catalog" />
          </div>
        )}
        {rows && (
          <div className="mb-12">
            {rows.featured.length > 0 && (
              <Row title={t("featured")}>
                {rows.featured.map((course, index) => (
                  <li key={course.slug} className={item}>
                    <CourseCard course={course} priority={index < 2} />
                  </li>
                ))}
              </Row>
            )}
            {rows.paths.length > 0 && (
              <Row title={t("paths")} href="/paths" linkLabel={t("allPaths")}>
                {rows.paths.map((path) => (
                  <li key={path.slug} className={item}>
                    <PathCard path={path} />
                  </li>
                ))}
              </Row>
            )}
            {rows.subjects.map((row) => (
              <Row
                key={row.subject.slug}
                title={row.subject.name}
                href={`/subjects/${row.subject.slug}`}
                linkLabel={t("seeAll", { subject: row.subject.name })}
              >
                {row.courses.map((course) => (
                  <li key={course.slug} className={item}>
                    <CourseCard course={course} />
                  </li>
                ))}
              </Row>
            ))}
          </div>
        )}
      </CatalogBrowser>
    </div>
  );
}
