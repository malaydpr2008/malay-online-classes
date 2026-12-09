import type { ReactNode } from "react";
import { getTranslations } from "next-intl/server";
import { CatalogBrowser } from "@/components/courses/CatalogBrowser";
import { CourseCard } from "@/components/courses/CourseCard";
import { PathCard } from "@/components/courses/PathCard";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import type { Catalog, CatalogRows } from "@/lib/courses";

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

/**
 * /courses (US3, research R6): rows when no filter is set, otherwise a filtered grid. Server markup
 * shared by the public route and the admin preview (slice 018d US3: no rows, no "Continue learning").
 */
export async function CatalogView({
  catalog,
  rows,
  locale,
  islands,
}: {
  catalog: Catalog;
  rows: CatalogRows | null;
  locale: Locale;
  islands?: { continueRow?: ReactNode };
}) {
  const t = await getTranslations("catalog");
  const item = "w-72 shrink-0 snap-start sm:w-auto";

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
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
        {rows && islands?.continueRow && <div className="continue-frame mb-10">{islands.continueRow}</div>}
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
