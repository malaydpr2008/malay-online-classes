import { Search, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import { answersHref, type QuestionList, type QuestionParams } from "@/lib/qa";

function Chip({ href, active, children }: { href: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      prefetch={false}
      aria-current={active ? "true" : undefined}
      className={`inline-flex min-h-11 items-center rounded-full border px-4 text-sm font-semibold whitespace-nowrap ${
        active ? "border-accent bg-accent-soft text-text" : "border-border bg-surface text-muted hover:text-text"
      }`}
    >
      {children}
    </Link>
  );
}

/**
 * Search box, subject and topic chips and sort for /answers (FR-006, FR-007). A GET form and plain
 * links in the shared URL scheme, so it works without JavaScript and every view can be shared.
 */
export function QuestionFilters({
  params,
  facets,
  formAction,
}: {
  params: QuestionParams;
  facets: QuestionList["facets"];
  /** `/answers` with the locale prefix (a plain GET form, not a locale-aware Link). */
  formAction: string;
}) {
  const t = useTranslations("qa");
  const reset = { page: undefined };
  return (
    <div className="space-y-4">
      {/* slice 010: typing swaps the chips and results in place (shell script `catalog` handler) */}
      <form role="search" action={formAction} method="get" className="flex gap-2" data-enhance="catalog">
        {params.subject && <input type="hidden" name="subject" value={params.subject} />}
        {params.tag && <input type="hidden" name="tag" value={params.tag} />}
        <label htmlFor="answers-q" className="sr-only">
          {t("searchLabel")}
        </label>
        <div className="relative flex-1">
          <Search
            aria-hidden="true"
            className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted"
          />
          <input
            id="answers-q"
            type="search"
            name="q"
            defaultValue={params.q ?? ""}
            maxLength={100}
            placeholder={t("searchPlaceholder")}
            className="min-h-11 w-full rounded-md border border-border bg-surface ps-9 pe-3 text-text placeholder:text-muted"
          />
        </div>
        <button type="submit" className="min-h-11 rounded-md bg-primary px-4 font-semibold text-on-primary">
          {t("searchSubmit")}
        </button>
      </form>
      <div className="space-y-4" data-catalog-swap="answers-filters">
        {params.q && (
          <Link
            href={answersHref(params, { q: undefined, ...reset })}
            prefetch={false}
            className="inline-flex min-h-11 items-center gap-1 text-sm font-semibold text-text underline underline-offset-4"
          >
            <X aria-hidden="true" className="size-4" />
            {t("clearSearch")}
          </Link>
        )}
        {facets.subjects.length > 1 && (
          <nav
            aria-label={t("subjectFilter")}
            className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 sm:mx-0 sm:flex-wrap sm:px-0"
          >
            <Chip href={answersHref(params, { subject: undefined, ...reset })} active={!params.subject}>
              {t("allSubjects")}
            </Chip>
            {facets.subjects.map((option) => (
              <Chip
                key={option.value}
                href={answersHref(params, { subject: option.value, ...reset })}
                active={params.subject === option.value}
              >
                {option.label}
              </Chip>
            ))}
          </nav>
        )}
        {facets.tags.length > 0 && (
          <nav
            aria-label={t("tagFilter")}
            className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 sm:mx-0 sm:flex-wrap sm:px-0"
          >
            <Chip href={answersHref(params, { tag: undefined, ...reset })} active={!params.tag}>
              {t("allTopics")}
            </Chip>
            {facets.tags.map((option) => (
              <Chip
                key={option.value}
                href={answersHref(params, { tag: option.value, ...reset })}
                active={params.tag === option.value}
              >
                {option.label}
              </Chip>
            ))}
          </nav>
        )}
        {!params.q && (
          <nav aria-label={t("sortLabel")} className="flex gap-2">
            <Chip href={answersHref(params, { sort: undefined, ...reset })} active={params.sort !== "liked"}>
              {t("sortNewest")}
            </Chip>
            <Chip href={answersHref(params, { sort: "liked", ...reset })} active={params.sort === "liked"}>
              {t("sortLiked")}
            </Chip>
          </nav>
        )}
      </div>
    </div>
  );
}
