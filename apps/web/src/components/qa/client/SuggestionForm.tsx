"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useEffect, useId, useRef, useState } from "react";
import { Link } from "@/i18n/navigation";
import { SimilarQuestions } from "./SimilarQuestions";
import { listSuggestions, type SubjectChoice, submitSuggestion } from "@/lib/qa/api";

const TITLE_MIN = 10;
const TITLE_MAX = 150;
const DETAILS_MAX = 1500;
const DRAFT_KEY = "moc:qa-draft";

type Draft = { title: string; details: string; subject: string; credit: boolean };
const EMPTY: Draft = { title: "", details: "", subject: "", credit: false };

function readDraft(): Draft | null {
  try {
    const raw = sessionStorage.getItem(DRAFT_KEY);
    return raw ? { ...EMPTY, ...(JSON.parse(raw) as Partial<Draft>) } : null;
  } catch {
    return null;
  }
}

function writeDraft(draft: Draft | null) {
  try {
    if (draft) sessionStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
    else sessionStorage.removeItem(DRAFT_KEY);
  } catch {
    // private mode: the draft only lives in the form
  }
}

/**
 * "Ask a question" (007 US3, FR-010, FR-016): title, optional details and subject, and an
 * unticked "show my name" box. Visitors sign in and come back with what they typed (this tab only).
 * The server decides lengths, limits and duplicates; this form only helps with counters.
 */
export function SuggestionForm() {
  const t = useTranslations("qa");
  const locale = useLocale() as "en" | "hi";
  const id = useId();
  const [state, setState] = useState<"loading" | "anonymous" | "ready" | "sending" | "sent">("loading");
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [subjects, setSubjects] = useState<SubjectChoice[]>([]);
  const [name, setName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const statusRef = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    listSuggestions(locale).then((page) => {
      if (!page) return setState("anonymous");
      const saved = readDraft(); // typed before the sign-in round trip
      if (saved) setDraft(saved);
      setSubjects(page.subjects);
      setName(page.your_name);
      setState("ready");
    });
  }, [locale]);

  function update(changes: Partial<Draft>) {
    setDraft((current) => {
      const next = { ...current, ...changes };
      writeDraft(next);
      return next;
    });
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (draft.title.trim().length < TITLE_MIN) {
      setError(t("tooShort"));
      return;
    }
    setState("sending");
    setError(null);
    const result = await submitSuggestion(locale, {
      title: draft.title,
      details: draft.details,
      subject: draft.subject,
      credit_consent: draft.credit,
    });
    if (result.ok) {
      writeDraft(null);
      setDraft(EMPTY);
      setState("sent");
      requestAnimationFrame(() => statusRef.current?.focus());
      return;
    }
    setState("ready");
    setError(
      result.reason === "limit" ? t("dailyLimit") : result.reason === "invalid" ? t("tooShort") : t("submitFailed"),
    );
  }

  const loginHref = { pathname: "/auth/login", query: { next: `${locale === "hi" ? "/hi" : ""}/answers/ask` } };

  if (state === "loading") {
    return <div className="h-96 animate-pulse rounded-lg bg-surface-2" aria-hidden="true" />;
  }
  if (state === "anonymous") {
    return (
      <div className="rounded-lg border border-border bg-surface p-6">
        <p className="text-text">{t("formIntro")}</p>
        <Link
          href={loginHref}
          className="mt-4 inline-flex min-h-11 items-center rounded-md bg-primary px-5 font-semibold text-on-primary"
          data-testid="ask-sign-in"
        >
          {t("signInToAsk")}
        </Link>
      </div>
    );
  }
  if (state === "sent") {
    return (
      <div className="rounded-lg border border-border bg-surface p-6">
        <p
          ref={statusRef}
          tabIndex={-1}
          role="status"
          className="text-lg text-text focus:outline-none"
          data-testid="ask-sent"
        >
          {t("submitted")}
        </p>
        <div className="mt-4 flex flex-wrap gap-4">
          <Link
            href="/me/questions"
            className="inline-flex min-h-11 items-center font-semibold text-text underline underline-offset-4"
          >
            {t("myQuestions")}
          </Link>
          <button
            type="button"
            onClick={() => setState("ready")}
            className="inline-flex min-h-11 items-center font-semibold text-text underline underline-offset-4"
          >
            {t("askAnother")}
          </button>
        </div>
      </div>
    );
  }

  const titleLeft = TITLE_MAX - draft.title.length;
  const detailsLeft = DETAILS_MAX - draft.details.length;
  return (
    <form onSubmit={onSubmit} noValidate className="space-y-6" data-testid="ask-form">
      <p className="text-muted">{t("formIntro")}</p>
      <div>
        <label htmlFor={`${id}-title`} className="block font-semibold text-text">
          {t("fieldTitle")}
        </label>
        <p id={`${id}-title-hint`} className="mt-1 text-sm text-muted">
          {t("fieldTitleHint")}
        </p>
        <input
          id={`${id}-title`}
          name="title"
          required
          maxLength={TITLE_MAX}
          value={draft.title}
          onChange={(event) => update({ title: event.target.value })}
          aria-describedby={`${id}-title-hint ${id}-title-count`}
          aria-invalid={error === t("tooShort") ? true : undefined}
          className="mt-2 min-h-11 w-full rounded-md border border-border bg-surface px-3 text-text"
        />
        <p id={`${id}-title-count`} className="mt-1 text-xs text-muted" aria-live={titleLeft <= 20 ? "polite" : "off"}>
          {t("charsLeft", { count: titleLeft })}
        </p>
        <SimilarQuestions text={`${draft.title} ${draft.details}`} locale={locale} title={t("similarTitle")} />
      </div>
      <div>
        <label htmlFor={`${id}-details`} className="block font-semibold text-text">
          {t("fieldDetails")}
        </label>
        <p id={`${id}-details-hint`} className="mt-1 text-sm text-muted">
          {t("fieldDetailsHint")}
        </p>
        <textarea
          id={`${id}-details`}
          name="details"
          rows={5}
          maxLength={DETAILS_MAX}
          value={draft.details}
          onChange={(event) => update({ details: event.target.value })}
          aria-describedby={`${id}-details-hint ${id}-details-count`}
          className="mt-2 w-full rounded-md border border-border bg-surface p-3 text-text"
        />
        <p
          id={`${id}-details-count`}
          className="mt-1 text-xs text-muted"
          aria-live={detailsLeft <= 100 ? "polite" : "off"}
        >
          {t("charsLeft", { count: detailsLeft })}
        </p>
      </div>
      {subjects.length > 0 && (
        <div>
          <label htmlFor={`${id}-subject`} className="block font-semibold text-text">
            {t("fieldSubject")}
          </label>
          <select
            id={`${id}-subject`}
            name="subject"
            value={draft.subject}
            onChange={(event) => update({ subject: event.target.value })}
            className="mt-2 min-h-11 w-full rounded-md border border-border bg-surface px-3 text-text sm:w-auto"
          >
            <option value="">{t("noSubject")}</option>
            {subjects.map((subject) => (
              <option key={subject.value} value={subject.value}>
                {subject.label}
              </option>
            ))}
          </select>
        </div>
      )}
      {name && (
        <div className="flex gap-3">
          <input
            id={`${id}-credit`}
            type="checkbox"
            checked={draft.credit}
            onChange={(event) => update({ credit: event.target.checked })}
            aria-describedby={`${id}-credit-hint`}
            className="mt-1 size-5 accent-[var(--moc-accent)]"
          />
          <div>
            <label htmlFor={`${id}-credit`} className="font-semibold text-text">
              {t("creditConsent", { name })}
            </label>
            <p id={`${id}-credit-hint`} className="text-sm text-muted">
              {t("creditConsentHint")}
            </p>
          </div>
        </div>
      )}
      {error && (
        <p role="alert" className="text-danger" data-testid="ask-error">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={state === "sending"}
        className="min-h-11 rounded-md bg-primary px-6 font-semibold text-on-primary disabled:opacity-60"
      >
        {state === "sending" ? t("sending") : t("submit")}
      </button>
    </form>
  );
}
