"use client";

import { useLocale, useTranslations } from "next-intl";
import { type ReactNode, useCallback } from "react";
import { Badge } from "@/components/ui/badge";
import { Checkbox } from "@/components/ui/choice";
import type { Place, Result, Role } from "@/lib/setu";
import { ROLES } from "@/lib/setu";

// What the Vidya Setu pages share (slice 024).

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
