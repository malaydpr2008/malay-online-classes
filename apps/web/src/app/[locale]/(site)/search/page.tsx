import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { ResultBody } from "@/components/search/ResultBody";
import { SearchBox } from "@/components/search/client/SearchBox";
import { SearchMessages } from "@/components/search/SearchMessages";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { KINDS, MIN_QUERY, type SearchKind, type SearchResult, serverSearch } from "@/lib/search/api";
import { pageMetadata } from "@/lib/seo";
import { buttonClasses } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { SearchArt } from "@/components/ui/illustrations";

type Params = Record<string, string | string[] | undefined>;
type Props = { params: Promise<{ locale: Locale }>; searchParams: Promise<Params> };

const GROUP_LABEL = {
  course: "groupCourses",
  lesson: "groupLessons",
  question: "groupAnswers",
  path: "groupPaths",
} as const;

function one(value: string | string[] | undefined): string {
  return (Array.isArray(value) ? value[0] : value) ?? "";
}

function readQuery(params: Params) {
  const q = one(params.q).trim().slice(0, 200);
  const kindParam = one(params.kind);
  const kind = (KINDS as string[]).includes(kindParam) ? (kindParam as SearchKind) : undefined;
  const page = Math.max(1, Number.parseInt(one(params.page), 10) || 1);
  return { q, kind, page };
}

function href(q: string, kind?: SearchKind, page?: number) {
  return { pathname: "/search", query: { q, ...(kind && { kind }), ...(page && page > 1 && { page: String(page) }) } };
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "search" });
  // results pages are for people, not search engines (FR-012); robots.txt disallows them too
  return pageMetadata({ locale, path: "/search", title: t("metaTitle"), description: t("intro"), noindex: true });
}

function ResultList({ results }: { results: SearchResult[] }) {
  return (
    <ul className="divide-y divide-border rounded-lg border border-border bg-surface">
      {results.map((result) => (
        <li key={`${result.kind}-${result.key}`}>
          <Link
            href={result.path}
            prefetch={false}
            className="block px-3 py-3 hover:bg-surface-2 focus-visible:outline-2 focus-visible:outline-focus"
          >
            <ResultBody result={result} />
          </Link>
        </li>
      ))}
    </ul>
  );
}

/**
 * The full search results page (slice 010 US1, FR-012): a plain GET form that works without JavaScript
 * (the search icon's no-JS target and "See all results"), grouped results, or one kind with paging.
 * Rendered per request; never indexed.
 */
export default async function SearchPage({ params, searchParams }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("search");
  const { q, kind, page } = readQuery(await searchParams);
  const found = q.length >= MIN_QUERY ? await serverSearch(q, locale, kind, page) : null;
  const groups = found?.preview?.groups.filter((group) => group.results.length > 0) ?? [];
  const paged = found?.page;
  const total = paged ? paged.count : groups.reduce((sum, group) => sum + group.total, 0);
  const formAction = locale === "en" ? "/search" : `/${locale}/search`;

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6">
      <h1 className="text-3xl font-bold text-text">{q ? t("resultsFor", { query: q }) : t("title")}</h1>
      {!q && <p className="mt-2 text-muted">{t("intro")}</p>}
      <form method="get" action={formAction} role="search" className="mt-6 flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <SearchMessages>
            <SearchBox locale={locale} mode="page" initialQuery={q} />
          </SearchMessages>
        </div>
        {kind && <input type="hidden" name="kind" value={kind} />}
        <button
          type="submit"
          className="h-12 shrink-0 rounded-lg bg-accent px-4 font-semibold text-on-accent hover:opacity-90"
        >
          {t("submit")}
        </button>
      </form>

      {q.length > 0 && q.length < MIN_QUERY && <p className="mt-6 text-muted">{t("tooShort")}</p>}

      {q.length >= MIN_QUERY && (
        <>
          <nav aria-label={t("kindFilter")} className="mt-6 flex flex-wrap gap-2">
            {[undefined, ...KINDS].map((option) => {
              const current = option === kind;
              return (
                <Link
                  key={option ?? "all"}
                  href={href(q, option)}
                  prefetch={false}
                  aria-current={current ? "page" : undefined}
                  className={`inline-flex min-h-11 items-center rounded-full border px-4 text-sm ${
                    current ? "border-text bg-text text-bg" : "border-border text-text hover:bg-surface-2"
                  }`}
                >
                  {option ? t(GROUP_LABEL[option]) : t("kindAll")}
                </Link>
              );
            })}
          </nav>

          <p className="mt-4 text-sm text-muted" role="status">
            {found === null
              ? t("error")
              : total === 0
                ? t("resultsNone")
                : total === 1
                  ? t("resultsOne")
                  : t("resultsMany", { count: total })}
          </p>

          {found && total === 0 && (
            <EmptyState
              className="mt-6"
              level={2}
              art={<SearchArt />}
              title={t("empty", { query: q })}
              body={t("emptyHint")}
              action={
                <>
                  <Link href="/courses" className={buttonClasses({ variant: "primary" })}>
                    {t("browseCourses")}
                  </Link>
                  <Link href="/answers" className={buttonClasses({ variant: "outline" })}>
                    {t("browseAnswers")}
                  </Link>
                </>
              }
            />
          )}

          {groups.map((group) => (
            <section key={group.kind} className="mt-8" aria-labelledby={`group-${group.kind}`}>
              <div className="mb-2 flex items-baseline justify-between">
                <h2 id={`group-${group.kind}`} className="text-lg font-semibold text-text">
                  {t(GROUP_LABEL[group.kind])}
                </h2>
                {group.total > group.results.length && (
                  <Link
                    href={href(q, group.kind)}
                    prefetch={false}
                    className="text-sm text-text underline underline-offset-4"
                  >
                    {t("seeAllKind", { count: group.total })}
                  </Link>
                )}
              </div>
              <ResultList results={group.results} />
            </section>
          ))}

          {paged && paged.results.length > 0 && (
            <section className="mt-6">
              <h2 className="sr-only">{t(GROUP_LABEL[paged.kind])}</h2>
              <ResultList results={paged.results} />
              <nav className="mt-4 flex justify-between text-sm">
                {page > 1 ? (
                  <Link
                    href={href(q, kind, page - 1)}
                    prefetch={false}
                    className="inline-flex min-h-11 items-center underline underline-offset-4"
                  >
                    {t("previous")}
                  </Link>
                ) : (
                  <span />
                )}
                {paged.next && (
                  <Link
                    href={href(q, kind, paged.next)}
                    prefetch={false}
                    className="inline-flex min-h-11 items-center underline underline-offset-4"
                  >
                    {t("next")}
                  </Link>
                )}
              </nav>
            </section>
          )}
        </>
      )}
    </div>
  );
}
