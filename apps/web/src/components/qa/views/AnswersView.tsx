import { MessageCircleQuestion } from "lucide-react";
import { getTranslations } from "next-intl/server";
import { QuestionCard } from "@/components/qa/QuestionCard";
import { QuestionFilters } from "@/components/qa/QuestionFilters";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { answersHref, type QuestionList, type QuestionParams } from "@/lib/qa";
import { buttonClasses } from "@/components/ui/button";

const PAGE_SIZE = 12;

/**
 * /answers (007 US2, research R13): newest answers, subject and topic chips, "Most liked" and word
 * search. Server markup shared by the public route and the admin preview (slice 018d US3).
 */
export async function AnswersView({
  data,
  query,
  locale,
}: {
  data: QuestionList;
  query: QuestionParams;
  locale: Locale;
}) {
  const t = await getTranslations("qa");
  const empty = data.count === 0;
  const anyFilter = Boolean(query.q || query.subject || query.tag);

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <header className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="max-w-3xl">
          <h1 className="text-3xl font-bold text-text md:text-4xl">{t("title")}</h1>
          <p className="mt-3 text-lg text-muted">{t("intro")}</p>
        </div>
        <Link
          href="/answers/ask"
          prefetch={false}
          className={buttonClasses({ variant: "accent", className: "shrink-0 self-start" })}
        >
          <MessageCircleQuestion aria-hidden="true" className="size-5" />
          {t("ask")}
        </Link>
      </header>

      <QuestionFilters params={query} facets={data.facets} formAction={locale === "hi" ? "/hi/answers" : "/answers"} />

      <div data-catalog-swap="answers-results">
        <p className="mt-6 text-sm text-muted" role="status">
          {query.q ? t("resultsFor", { count: data.count, query: query.q }) : t("results", { count: data.count })}
        </p>

        {empty ? (
          <div className="mt-8 rounded-lg border border-dashed border-border bg-surface p-8 text-center">
            <p className="text-lg text-text">{anyFilter ? t("emptyResults") : t("emptyList")}</p>
            <Link
              href="/answers/ask"
              prefetch={false}
              className="mt-4 inline-flex min-h-11 items-center font-semibold text-text underline underline-offset-4"
            >
              {t("ask")}
            </Link>
          </div>
        ) : (
          <ul className="mt-4 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {data.results.map((question, index) => (
              <li key={question.slug} id={`result-${index + 1}`} className="scroll-mt-24">
                <QuestionCard question={question} priority={index < 2} />
              </li>
            ))}
          </ul>
        )}

        {data.next_page && (
          <div className="mt-10 text-center">
            <Link
              href={`${answersHref(query, { page: String(data.next_page) })}#result-${(data.next_page - 1) * PAGE_SIZE + 1}`}
              prefetch={false}
              scroll={false}
              className={buttonClasses({ variant: "outline", size: "lg" })}
            >
              {t("loadMore")}
            </Link>
          </div>
        )}
      </div>

      {!empty && (
        <aside className="mt-16 rounded-lg bg-surface-2 p-6 sm:flex sm:items-center sm:justify-between sm:gap-6">
          <p className="text-text">{t("askIntro")}</p>
          <Link
            href="/answers/ask"
            prefetch={false}
            className="mt-4 inline-flex min-h-11 shrink-0 items-center font-semibold text-text underline underline-offset-4 sm:mt-0"
          >
            {t("ask")}
          </Link>
        </aside>
      )}
    </div>
  );
}
