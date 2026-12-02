"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Link } from "@/i18n/navigation";
import { listSuggestions, setCredit, type Suggestion, withdraw } from "@/lib/qa/api";
import { Checkbox } from "@/components/ui/choice";
import { Skeleton } from "@/components/ui/skeleton";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { QuestionsArt } from "@/components/ui/illustrations";

const STATUS_STYLE: Record<Suggestion["status"], string> = {
  new: "bg-surface-2 text-text",
  accepted: "bg-accent-soft text-text",
  answered: "border border-success bg-surface text-text",
  declined: "bg-surface-2 text-muted",
  withdrawn: "bg-surface-2 text-muted",
};

/** "My questions" (007 FR-014): the learner's suggestions, newest first, with what happened. */
export function MySuggestions() {
  const t = useTranslations("qa");
  const locale = useLocale() as "en" | "hi";
  const [rows, setRows] = useState<Suggestion[] | null>(null);
  const [next, setNext] = useState<string | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    listSuggestions(locale).then((page) => {
      setRows(page?.results ?? []);
      setNext(page?.next ?? null);
    });
  }, [locale]);

  async function more() {
    if (!next) return;
    const page = await listSuggestions(locale, next);
    setRows((current) => [...(current ?? []), ...(page?.results ?? [])]);
    setNext(page?.next ?? null);
  }

  function replace(updated: Suggestion | null) {
    setError(!updated);
    if (updated) setRows((current) => (current ?? []).map((row) => (row.id === updated.id ? updated : row)));
  }

  if (rows === null)
    return (
      <div aria-hidden="true" className="space-y-4">
        <Skeleton shape="block" />
        <Skeleton shape="block" />
      </div>
    );

  const format = new Intl.DateTimeFormat(locale, { dateStyle: "medium" });
  return (
    <section aria-labelledby="my-questions" data-testid="my-questions">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 id="my-questions" className="text-2xl font-bold text-text">
            {t("myQuestions")}
          </h2>
          <p className="mt-1 text-muted">{t("myQuestionsIntro")}</p>
        </div>
        <Link
          href="/answers/ask"
          className="inline-flex min-h-11 items-center font-semibold text-text underline underline-offset-4"
        >
          {t("ask")}
        </Link>
      </div>
      {error && (
        <p role="alert" className="mt-4 text-danger">
          {t("actionFailed")}
        </p>
      )}
      {rows.length === 0 ? (
        <EmptyState
          className="mt-6"
          level={3}
          art={<QuestionsArt />}
          title={t("noSuggestions")}
          action={
            <Link href="/answers/ask" className={buttonClasses({ variant: "accent" })}>
              {t("ask")}
            </Link>
          }
        />
      ) : (
        <ul className="mt-6 space-y-4">
          {rows.map((row) => (
            <li key={row.id} className={cardClasses({ className: "p-5" })} data-testid="my-question">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <h3 className="font-semibold text-text">{row.title}</h3>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${STATUS_STYLE[row.status]}`}
                  data-testid="my-question-status"
                >
                  {t(`status.${row.status}`)}
                </span>
              </div>
              <p className="mt-1 text-sm text-muted">
                {t("sentOn", { date: format.format(new Date(row.created_at)) })}
                {row.subject && <> · {row.subject.name}</>}
              </p>
              {row.decline_reason && <p className="mt-2 text-sm text-text">{t(`reason.${row.decline_reason}`)}</p>}
              {row.staff_note && <p className="mt-1 text-sm text-text">{t("noteFromUs", { note: row.staff_note })}</p>}
              {row.question && (
                <Link
                  href={row.question.path}
                  className="mt-3 inline-flex min-h-11 items-center font-semibold text-text underline underline-offset-4"
                >
                  {row.status === "answered" ? t("seeAnswer") : t("seeExisting")}: {row.question.title}
                </Link>
              )}
              <div className="mt-3 flex flex-wrap items-center gap-4">
                {row.status !== "withdrawn" && (
                  <Checkbox
                    checked={row.credit_consent}
                    onChange={async (event) => replace(await setCredit(locale, row.id, event.target.checked))}
                    label={t("showMyName")}
                    className="text-sm"
                  />
                )}
                {row.status === "new" && (
                  <button
                    type="button"
                    onClick={async () => {
                      if (window.confirm(t("confirmWithdraw"))) replace(await withdraw(locale, row.id));
                    }}
                    className="inline-flex min-h-11 items-center text-sm font-semibold text-danger underline underline-offset-4"
                  >
                    {t("withdraw")}
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      {next && (
        <button
          type="button"
          onClick={more}
          className="mt-6 inline-flex min-h-11 items-center rounded-md border border-border px-5 font-semibold text-text"
        >
          {t("loadMore")}
        </button>
      )}
    </section>
  );
}
