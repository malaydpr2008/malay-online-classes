import { Search, SearchX, SlidersHorizontal } from "lucide-react";
import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import type { Catalog } from "@/lib/courses";
import { CourseCard } from "./CourseCard";

const PAGE_SIZE = 24;

type Facet = keyof Catalog["facets"];
const FACETS: Facet[] = ["subject", "format", "level", "language", "duration"];

/** The sort the API applies when none is given: relevance with a query (slice 010), else recommended. */
function defaultSort(applied: Catalog["applied"]) {
  return applied.q ? "relevance" : "recommended";
}

/** The URL of the next "Load more" step: same filters, page + 1, focus on the first new card. */
function nextPageHref(basePath: string, applied: Catalog["applied"], page: number, fixed: Facet[]): string {
  const query = new URLSearchParams();
  if (applied.q) query.set("q", applied.q);
  for (const facet of FACETS) {
    if (fixed.includes(facet)) continue;
    for (const value of applied[facet]) query.append(facet, value);
  }
  if (applied.sort !== defaultSort(applied)) query.set("sort", applied.sort);
  query.set("page", String(page));
  return `${basePath}?${query.toString()}#result-${(page - 1) * PAGE_SIZE + 1}`;
}

function FacetFieldset({
  facet,
  options,
  selected,
}: {
  facet: Facet;
  options: Catalog["facets"][Facet];
  selected: string[];
}) {
  const t = useTranslations("catalog");
  const tCourse = useTranslations("course");
  if (!options.length) return null;
  const label = (value: string, fallback: string) => {
    if (facet === "subject") return fallback;
    if (facet === "duration") return t(`duration.${value}` as "duration.lt1h");
    return tCourse(`${facet}.${value}` as "format.text");
  };
  return (
    <fieldset className="border-t border-border pt-4">
      <legend className="mb-2 text-sm font-semibold text-text">{t(`facet.${facet}`)}</legend>
      <ul className="space-y-1">
        {options.map((option) => (
          <li key={option.value}>
            <label className="flex min-h-11 cursor-pointer items-center gap-3 rounded-md px-2 text-sm text-text hover:bg-surface-2">
              <input
                type="checkbox"
                name={facet}
                value={option.value}
                defaultChecked={selected.includes(option.value)}
                className="size-4 accent-[var(--moc-accent)]"
              />
              <span className="flex-1">{label(option.value, option.label)}</span>
              <span className="text-xs text-muted">{option.count}</span>
            </label>
          </li>
        ))}
      </ul>
    </fieldset>
  );
}

/**
 * Catalog grid with a filter form that works without JavaScript (GET form → same URL scheme as the
 * API; research R6). The shell script applies them on change (`data-enhance="catalog"`).
 * Used by /courses (filtered view) and /subjects/[subject] (subject fixed).
 */
export function CatalogBrowser({
  data,
  basePath,
  formAction,
  fixed = [],
  showResults = true,
  children,
}: {
  data: Catalog;
  basePath: string;
  /** `basePath` with the locale prefix (a plain GET form, not a locale-aware Link). */
  formAction: string;
  fixed?: Facet[];
  /** False on the unfiltered catalog, where the rows replace the grid (US3-1). */
  showResults?: boolean;
  children?: React.ReactNode;
}) {
  const t = useTranslations("catalog");
  const anyApplied =
    Boolean(data.applied.q) || FACETS.some((facet) => !fixed.includes(facet) && data.applied[facet].length > 0);
  const sorts = [
    ...(data.applied.q ? (["relevance"] as const) : []),
    "recommended",
    "newest",
    "most_watched",
    "shortest",
  ] as const;

  // Search words (slice 010 US3): their own form above the results, carrying the chosen filters, so
  // typing keeps focus while the shell script swaps the results (`data-catalog-swap`) underneath.
  const searchForm = (
    <form method="get" action={formAction} role="search" className="mb-6" data-enhance="catalog">
      <label htmlFor="catalog-q" className="sr-only">
        {t("searchLabel")}
      </label>
      <div className="flex items-center gap-2 rounded-lg border border-border bg-surface px-3 focus-within:ring-2 focus-within:ring-focus">
        <Search aria-hidden="true" className="size-5 shrink-0 text-muted" />
        <input
          id="catalog-q"
          type="search"
          name="q"
          defaultValue={data.applied.q}
          placeholder={t("searchPlaceholder")}
          maxLength={200}
          autoComplete="off"
          enterKeyHint="search"
          className="h-12 w-full min-w-0 bg-transparent text-base text-text placeholder:text-muted focus:outline-none"
        />
      </div>
      {FACETS.filter((facet) => !fixed.includes(facet)).flatMap((facet) =>
        data.applied[facet].map((value) => (
          <input key={`${facet}-${value}`} type="hidden" name={facet} value={value} />
        )),
      )}
      {data.applied.sort !== defaultSort(data.applied) && data.applied.sort !== "relevance" && (
        <input type="hidden" name="sort" value={data.applied.sort} />
      )}
    </form>
  );

  const form = (
    <form method="get" action={formAction} className="space-y-4" data-catalog-form="" data-enhance="catalog">
      {data.applied.q && <input type="hidden" name="q" value={data.applied.q} />}
      <label className="block text-sm font-semibold text-text">
        {t("sortBy")}
        <select
          name="sort"
          defaultValue={data.applied.sort}
          className="mt-2 block min-h-11 w-full rounded-md border border-border bg-surface px-3 text-text"
        >
          {sorts.map((sort) => (
            <option key={sort} value={sort}>
              {t(`sort.${sort}`)}
            </option>
          ))}
        </select>
      </label>
      {FACETS.filter((facet) => !fixed.includes(facet)).map((facet) => (
        <FacetFieldset key={facet} facet={facet} options={data.facets[facet]} selected={data.applied[facet]} />
      ))}
      <div className="flex flex-wrap gap-3 border-t border-border pt-4">
        <button
          type="submit"
          data-apply=""
          className="min-h-11 rounded-md bg-primary px-4 font-semibold text-on-primary hover:opacity-90"
        >
          {t("apply")}
        </button>
        {anyApplied && (
          <Link
            href={basePath}
            className="inline-flex min-h-11 items-center px-2 text-sm font-semibold text-text underline underline-offset-4"
          >
            {t("clear")}
          </Link>
        )}
      </div>
    </form>
  );

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-8 lg:grid-cols-[16rem_minmax(0,1fr)]">
      <div>
        <details className="rounded-lg border border-border bg-surface lg:hidden">
          <summary className="flex min-h-11 cursor-pointer items-center gap-2 px-4 py-3 font-semibold text-text">
            <SlidersHorizontal aria-hidden="true" className="size-4" />
            {t("filters")}
          </summary>
          <div className="px-4 pb-4" data-catalog-swap="filters-mobile">
            {form}
          </div>
        </details>
        <aside aria-label={t("filters")} className="hidden lg:block" data-catalog-swap="filters">
          {form}
        </aside>
      </div>
      <section aria-labelledby={showResults ? "catalog-results" : undefined}>
        {searchForm}
        <div data-catalog-swap="results">
          {children}
          {showResults && (
            <>
              <h2 id="catalog-results" className="scroll-mt-24 text-lg font-semibold text-text" aria-live="polite">
                {t("results", { count: data.count })}
              </h2>
              {data.results.length === 0 ? (
                <div className="mt-6 rounded-lg border border-dashed border-border p-10 text-center">
                  <SearchX aria-hidden="true" className="mx-auto size-10 text-muted" />
                  <p className="mt-4 text-lg font-semibold text-text">{t("emptyTitle")}</p>
                  <p className="mt-1 text-muted">{t("emptyBody")}</p>
                  <Link
                    href={basePath}
                    className="mt-6 inline-flex min-h-11 items-center rounded-md bg-primary px-4 font-semibold text-on-primary"
                  >
                    {t("clear")}
                  </Link>
                </div>
              ) : (
                <ul className="mt-4 grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                  {data.results.map((course, index) => (
                    <li key={course.slug} id={`result-${index + 1}`} className="scroll-mt-24">
                      <CourseCard course={course} priority={index < 2} />
                    </li>
                  ))}
                </ul>
              )}
              {data.next_page && (
                <div className="mt-8 text-center">
                  <Link
                    href={nextPageHref(basePath, data.applied, data.next_page, fixed)}
                    scroll={false}
                    className="inline-flex min-h-11 items-center rounded-md border border-border bg-surface px-5 font-semibold text-text hover:bg-surface-2"
                  >
                    {t("loadMore")}
                  </Link>
                </div>
              )}
            </>
          )}
        </div>
      </section>
    </div>
  );
}
