"use client";

import { useLocale, useTranslations } from "next-intl";
import { type ReactNode, useCallback, useRef, useState } from "react";
import { ErrorSummary, Notice, TextField } from "@/components/auth/fields";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/choice";
import type { Place, RegistrationStatus, Result, Role } from "@/lib/setu";
import { ROLES } from "@/lib/setu";

// What the pages of the institute service (formerly Vidya Setu) share (slice 024).

const KNOWN = [
  "telegram_missing",
  "already_waiting",
  "already_decided",
  "last_head",
  "paused",
  "role_missing",
  "required",
  "phone",
  "too_large",
  "not_readable",
  // slice 025
  "name_taken",
  "in_use",
  "times",
  "course_gone",
  "batch_gone",
  "batch_full",
  "person_gone",
  "registration_gone",
  "student_gone",
  "already_sent",
  "too_many",
  "not_open",
  "reason_missing",
  "too_long",
  "choice",
  "date",
  "agreement",
  "choices",
  "paper_too_large",
  "slip_gone",
  "already_connected",
  "self_taken",
  "page_empty",
  "page_unchanged",
  "picture_gone",
  // slice 026
  "no_signer",
  "kind_off",
  "amount",
  "receipt_date",
  "already_cancelled",
  "future",
  "day_closed",
  "empty",
  "not_in_batch",
  "no_batch",
  "valid_until",
] as const;

/** Words for why something didn't work; a plain "try again" for what we have no words for. */
export function useProblem() {
  const t = useTranslations("setu");
  return useCallback(
    ({ code, status }: Pick<Result<unknown>, "code" | "status">): string => {
      const known = KNOWN.find((name) => name === code);
      if (known) return t(`errors.${known}`);
      return t(status === 429 ? "tooMany" : "failed");
    },
    [t],
  );
}

/** The codes of a form (400), by field, in words. */
export function useFieldErrors() {
  const problem = useProblem();
  return useCallback(
    ({ fields, status }: Pick<Result<unknown>, "fields" | "status">): Record<string, string> =>
      Object.fromEntries(
        Object.entries(fields ?? {}).map(([name, codes]) => [name, problem({ code: codes[0], status })]),
      ),
    [problem],
  );
}

/**
 * Runs a change inside an institute and says what came of it. `after` loads the page's rows again; a code that ran out, a
 * role taken away or a pause asks the frame again.
 */
export function useChange(reload: () => Promise<unknown>, after: () => Promise<unknown>) {
  const problem = useProblem();
  const [said, setSaid] = useState<{ notice?: string; error?: string }>({});
  const run = async <T,>(change: () => Promise<Result<T>>, notice?: string): Promise<Result<T>> => {
    setSaid({});
    const answer = await change();
    const worked = answer.status >= 200 && answer.status < 300;
    setSaid(worked ? { notice } : { error: problem(answer) });
    if (worked) await after();
    else if (answer.status === 403 || answer.code === "paused") void reload();
    return answer;
  };
  return { ...said, run };
}

export function Said({ notice, error }: { notice?: string; error?: string }) {
  return (
    <>
      {notice ? <Notice>{notice}</Notice> : null}
      <ErrorSummary errors={error ? [error] : []} />
    </>
  );
}

export function useRoleNames() {
  const t = useTranslations("setu.roles");
  return useCallback((roles: readonly Role[]) => roles.map((role) => t(role)).join(", "), [t]);
}

export function useDay() {
  const locale = useLocale();
  return useCallback(
    (moment: string, withTime = false) =>
      new Intl.DateTimeFormat(locale === "hi" ? "hi-IN" : "en-IN", {
        dateStyle: "medium",
        ...(withTime ? { timeStyle: "short" as const } : {}),
        timeZone: "Asia/Kolkata",
      }).format(new Date(moment)),
    [locale],
  );
}

const LOOKS = { waiting: "info", approved: "success", declined: "danger", paused: "warning" } as const;

export function StatusBadge({ status }: { status: Place["status"] }) {
  const t = useTranslations("setu.status");
  return <Badge variant={LOOKS[status]}>{t(status)}</Badge>;
}

const REGISTRATION = {
  new: "info",
  contact: "accent",
  waiting: "warning",
  accepted: "success",
  declined: "danger",
} as const;

export function RegistrationBadge({ status }: { status: RegistrationStatus }) {
  const t = useTranslations("setu.registrationStatus");
  return <Badge variant={REGISTRATION[status]}>{t(status)}</Badge>;
}

/** Weekdays of a batch: 1 is Monday. "Mon to Sat" when they follow each other. */
export function useDays() {
  const t = useTranslations("setu.batch");
  const locale = useLocale();
  return useCallback(
    (days: readonly number[], width: "short" | "long" = "short") => {
      const format = new Intl.DateTimeFormat(locale === "hi" ? "hi-IN" : "en-IN", { weekday: width, timeZone: "UTC" });
      const name = (day: number) => format.format(new Date(Date.UTC(2024, 0, day))); // 1 January 2024 was a Monday
      const first = days[0] ?? 1;
      const last = days.at(-1) ?? 1;
      return days.length > 2 && last - first === days.length - 1
        ? t("dayRange", { first: name(first), last: name(last) })
        : days.map(name).join(", ");
    },
    [locale, t],
  );
}

export function Loading() {
  const t = useTranslations("setu");
  return (
    <p role="status" className="text-muted">
      {t("loading")}
    </p>
  );
}

export function Part({ title, intro, children }: { title: string; intro?: ReactNode; children: ReactNode }) {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <h2 className="text-xl font-semibold text-text">{title}</h2>
        {intro ? <p className="max-w-2xl text-muted">{intro}</p> : null}
      </div>
      {children}
    </div>
  );
}

/** The four roles as tick boxes, each with what it may do. */
export function RoleBoxes({
  chosen,
  onChange,
  legend,
  error,
}: {
  chosen: readonly Role[];
  onChange: (roles: Role[]) => void;
  legend: string;
  error?: string;
}) {
  const t = useTranslations("setu");
  return (
    <fieldset>
      <legend className="text-sm font-semibold text-text">{legend}</legend>
      {ROLES.map((role) => (
        <Checkbox
          key={role}
          label={t(`roles.${role}`)}
          hint={t(`roleHints.${role}`)}
          checked={chosen.includes(role)}
          onChange={(event) =>
            onChange(event.target.checked ? [...chosen, role] : chosen.filter((other) => other !== role))
          }
        />
      ))}
      {error ? (
        <p role="alert" className="text-sm font-medium text-danger">
          {error}
        </p>
      ) : null}
    </fieldset>
  );
}

/** A link with the two ways people here send it. */
export function ShareLink({ url, text }: { url: string; text: string }) {
  const t = useTranslations("setu.people");
  const [copied, setCopied] = useState(false);
  const field = useRef<HTMLInputElement>(null);

  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch {
      field.current?.select(); // the browser refused: marked, ready to copy by hand
    }
  }

  return (
    <>
      <TextField ref={field} label={t("link")} value={url} readOnly />
      <div className="flex flex-wrap gap-3">
        <a
          href={`https://wa.me/?text=${encodeURIComponent(text)}`}
          target="_blank"
          rel="noopener noreferrer"
          className={buttonClasses({ variant: "primary" })}
        >
          {t("whatsapp")}
        </a>
        <Button variant="outline" onClick={() => void copy()}>
          {t("copy")}
        </Button>
        <span role="status" className="self-center text-sm text-text">
          {copied ? t("copied") : null}
        </span>
      </div>
    </>
  );
}
