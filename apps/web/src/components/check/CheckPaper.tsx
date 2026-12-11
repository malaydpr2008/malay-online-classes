"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useEffect, useState } from "react";
import { TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { useRouter } from "@/i18n/navigation";
import { checkPaper, type Checked } from "@/lib/setu";

const KINDS = ["receipt", "admission", "studies", "card"];
type Kind = "receipt" | "admission" | "studies" | "card";
type Seen = { code: string; found: Checked | null; status: number };

/**
 * `/check` and `/check/{code}`: is a printed paper real? (slice 026 US2). Asked from the browser, so the limit of 30 an
 * hour counts each person's address, not the website's. Five facts, never a person.
 */
export function CheckPaper({ code }: { code?: string }) {
  const t = useTranslations("check");
  const locale = useLocale();
  const router = useRouter();
  const [seen, setSeen] = useState<Seen | null>(null);

  useEffect(() => {
    if (!code) return;
    void checkPaper(code).then(({ data, status }) => setSeen({ code, found: data ?? null, status }));
  }, [code]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const typed = String(new FormData(event.currentTarget).get("code") ?? "").replace(/[^0-9a-z]/gi, "");
    if (typed) router.push(`/check/${typed.toUpperCase()}`);
  }

  const day = (iso: string) =>
    new Intl.DateTimeFormat(locale === "hi" ? "hi-IN" : "en-IN", { dateStyle: "long" }).format(
      new Date(`${iso}T12:00:00`),
    );
  const found = seen?.found;
  return (
    <div className="space-y-6">
      {code && seen === null ? (
        <p role="status" className="text-muted">
          {t("checking")}
        </p>
      ) : null}
      {found ? (
        <div
          role="status"
          className={cardClasses({ className: `max-w-xl space-y-3 p-6 ${found.valid ? "" : "border-danger"}` })}
          data-testid="check-result"
        >
          <p className={`text-2xl font-bold ${found.valid ? "text-success" : "text-danger"}`}>
            {found.valid
              ? t("valid")
              : found.cancelled_on
                ? t("cancelled", { date: day(found.cancelled_on) })
                : t("expired")}
          </p>
          <dl className="grid gap-3 sm:grid-cols-2">
            {(
              [
                [t("issuer"), found.issuer],
                [t("kind"), KINDS.includes(found.kind) ? t(`kinds.${found.kind as Kind}`) : found.kind],
                [t("number"), found.number],
                [t("date"), day(found.date)],
              ] as const
            ).map(([label, value]) => (
              <div key={label}>
                <dt className="text-sm text-muted">{label}</dt>
                <dd className="font-semibold break-words text-text">{value}</dd>
              </div>
            ))}
          </dl>
          <p className="text-sm text-muted">{t("compare")}</p>
        </div>
      ) : seen ? (
        <Alert variant="warning">
          {seen.status === 429 ? t("tooMany") : seen.status === 404 ? t("unknown") : t("failed")}
        </Alert>
      ) : null}
      <form onSubmit={submit} noValidate className="max-w-md space-y-4" aria-label={t("typeIt")}>
        <TextField
          label={t("code")}
          hint={t("codeHint")}
          name="code"
          maxLength={20}
          autoComplete="off"
          autoCapitalize="characters"
        />
        <Button type="submit" size="lg">
          {t("check")}
        </Button>
      </form>
    </div>
  );
}
