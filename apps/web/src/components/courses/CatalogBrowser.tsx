import { Search, SlidersHorizontal } from "lucide-react";
import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/choice";
import { EmptyState } from "@/components/ui/empty-state";
import { Label } from "@/components/ui/field";
import { SearchArt } from "@/components/ui/illustrations";
import { Input, Select } from "@/components/ui/input";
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
            <Checkbox
              name={facet}
              value={option.value}
              defaultChecked={selected.includes(option.value)}
              className="rounded-md px-2 py-2 text-sm hover:bg-surface-2"
              label={
                <span className="flex items-baseline justify-between gap-3 font-normal">
                  <span>{label(option.value, option.label)}</span>
                  <span className="text-xs text-muted tabular-nums">{option.count}</span>
                </span>
              }
            />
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
      <div className="relative">
        <Search
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 start-4 my-auto size-5 text-muted"
        />
        <Input
          id="catalog-q"
          type="search"
          name="q"
          defaultValue={data.applied.q}
          placeholder={t("searchPlaceholder")}
          maxLength={200}
          autoComplete="off"
          enterKeyHint="search"
          controlSize="lg"
          className="ps-12"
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
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="catalog-sort">{t("sortBy")}</Label>
        <Select id="catalog-sort" name="sort" defaultValue={data.applied.sort}>
          {sorts.map((sort) => (
            <option key={sort} value={sort}>
              {t(`sort.${sort}`)}
            </option>
          ))}
        </Select>
      </div>
      {FACETS.filter((facet) => !fixed.includes(facet)).map((facet) => (
        <FacetFieldset key={facet} facet={facet} options={data.facets[facet]} selected={data.applied[facet]} />
      ))}
      <div className="flex flex-wrap gap-3 border-t border-border pt-4">
        <button type="submit" data-apply="" className={buttonClasses({ variant: "primary" })}>
          {t("apply")}
        </button>
        {anyApplied && (
          <Link href={basePath} className={buttonClasses({ variant: "link", className: "px-2" })}>
            {t("clear")}
          </Link>
        )}
      </div>
    </form>
  );

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-8 lg:grid-cols-[16rem_minmax(0,1fr)]">
      <div>
        <details className={cardClasses({ className: "lg:hidden" })}>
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
                <EmptyState
                  className="mt-6"
                  level={3}
                  art={<SearchArt />}
                  title={t("emptyTitle")}
                  body={t("emptyBody")}
                  action={
                    <Link href={basePath} className={buttonClasses({ variant: "primary" })}>
                      {t("clear")}
                    </Link>
                  }
                />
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
                    className={buttonClasses({ variant: "outline", size: "lg" })}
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
