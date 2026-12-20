import type { ReactNode } from "react";
import { getTranslations } from "next-intl/server";
import { CatalogBrowser } from "@/components/courses/CatalogBrowser";
import { CourseCard } from "@/components/courses/CourseCard";
import { PathCard } from "@/components/courses/PathCard";
import { buttonClasses } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { LearningArt } from "@/components/ui/illustrations";
import { groupNav, type NavItem } from "@/config/nav";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { getSiteChrome } from "@/lib/cms";
import type { Catalog, CatalogRows } from "@/lib/courses";

/** True when the catalog has nothing public at all (no filter applied, no course). */
function nothingYet(catalog: Catalog, rows: CatalogRows | null): boolean {
  return rows !== null && catalog.count === 0;
}

/** True when the rows came back empty although courses exist (no featured course, no subject row). */
function rowsEmpty(rows: CatalogRows): boolean {
  return rows.featured.length === 0 && rows.paths.length === 0 && rows.subjects.every((row) => !row.courses.length);
}

/**
 * The menu's other live doors (026b US2-1): CMS links only, so a draft Shreeji Tutorials page stays hidden, and
 * empty sections are left out as in the header.
 */
async function otherDoors(locale: Locale): Promise<NavItem[]> {
  const chrome = await getSiteChrome(locale);
  const items = (chrome?.navigation ?? []).filter((item) => item.external || item.href !== "/courses");
  return groupNav(items, chrome?.sections, { learn: "", read: "", paths: "" }).flatMap((entry) =>
    entry.kind === "link" ? [entry.item] : entry.items,
  );
}

async function ComingSoon({ locale }: { locale: Locale }) {
  const t = await getTranslations("catalog");
  const doors = await otherDoors(locale);
  return (
    <EmptyState
      art={<LearningArt />}
      title={t("comingTitle")}
      body={t("comingBody")}
      action={
        doors.length ? (
          <ul className="flex flex-wrap justify-center gap-3">
            {doors.map((door) => (
              <li key={door.href}>
                {door.external ? (
                  <a href={door.href} className={buttonClasses({ variant: "outline" })}>
                    {door.label}
                  </a>
                ) : (
                  <Link href={door.href} className={buttonClasses({ variant: "outline" })}>
                    {door.label}
                  </Link>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <Link href="/" className={buttonClasses({ variant: "outline" })}>
            {t("backHome")}
          </Link>
        )
      }
    />
  );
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
  if (nothingYet(catalog, rows)) {
    // no live course yet (026b US2-1): say so, and point at what does exist; no filters over nothing
    return (
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <header className="mb-8 max-w-3xl">
          <h1 className="text-4xl font-extrabold tracking-heading text-text md:text-5xl">{t("title")}</h1>
        </header>
        <ComingSoon locale={locale} />
      </div>
    );
  }
  // rows came back empty while courses exist: list the courses straight away (US2-2, FR-006)
  const shownRows = rows && !rowsEmpty(rows) ? rows : null;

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
        showResults={!shownRows}
      >
        {shownRows && islands?.continueRow && <div className="continue-frame mb-10">{islands.continueRow}</div>}
        {shownRows && (
          <div className="mb-12">
            {shownRows.featured.length > 0 && (
              <Row title={t("featured")}>
                {shownRows.featured.map((course, index) => (
                  <li key={course.slug} className={item}>
                    <CourseCard course={course} priority={index < 2} />
                  </li>
                ))}
              </Row>
            )}
            {shownRows.paths.length > 0 && (
              <Row title={t("paths")} href="/paths" linkLabel={t("allPaths")}>
                {shownRows.paths.map((path) => (
                  <li key={path.slug} className={item}>
                    <PathCard path={path} />
                  </li>
                ))}
              </Row>
            )}
            {shownRows.subjects.map((row) => (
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
