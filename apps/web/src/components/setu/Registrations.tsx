"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import type { Schemas } from "@moc/api-client";
import { emptyFormAddress, getRegistrations, type RegistrationRow, type RegistrationStatus } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, RegistrationBadge, ShareLink, useDay } from "./parts";

const FILTERS = [undefined, "waiting", "accepted", "declined"] as const;
const UNDECIDED = ["new", "contact", "waiting"] as const;

/** `/institute/work/{slug}/registrations` (025 US2): who wants to join, and the link that brings them. */
export function Registrations() {
  const t = useTranslations("setu");
  const { institute, isHead } = useInstitute();
  const { slug } = institute;
  const [status, setStatus] = useState<RegistrationStatus>();
  const [found, setFound] = useState<Schemas["Registrations"] | "failed" | null>(null);
  const [sharing, setSharing] = useState(false);

  useEffect(() => {
    void getRegistrations(slug, status).then(({ data }) => setFound(data ?? "failed"));
  }, [slug, status]);

  const count = (filter?: RegistrationStatus) =>
    found && found !== "failed"
      ? (filter ? [filter] : UNDECIDED).reduce((sum, one) => sum + (found.counts[one] ?? 0), 0)
      : 0;
  return (
    <Part title={t("shell.nav.registrations")}>
      <div className="flex flex-wrap gap-3">
        <Button aria-expanded={sharing} onClick={() => setSharing(!sharing)}>
          {t("registrations.share")}
        </Button>
        {isHead ? (
          <Link
            href={`/institute/work/${slug}/form`}
            prefetch={false}
            className={buttonClasses({ variant: "outline" })}
          >
            {t("formSettings.title")}
          </Link>
        ) : null}
      </div>
      {sharing ? <Share slug={slug} name={institute.name} /> : null}
      <p className="text-text">
        {t("registrations.byHand")}{" "}
        {(["hi", "en"] as const).map((language) => (
          <a
            key={language}
            href={emptyFormAddress(slug, language)}
            className="me-4 inline-flex min-h-11 items-center font-semibold underline"
          >
            {t(`registrations.print.${language}`)}
          </a>
        ))}
      </p>
      {found === null ? (
        <Loading />
      ) : found === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : (
        <>
          <div role="group" aria-label={t("registrations.filter")} className="flex flex-wrap gap-2">
            {FILTERS.map((filter) => (
              <Button
                key={filter ?? "undecided"}
                variant="outline"
                size="sm"
                className="min-h-11"
                aria-pressed={status === filter}
                onClick={() => setStatus(filter)}
              >
                {filter ? t(`registrationStatus.${filter}`) : t("registrations.undecided")} ({count(filter)})
              </Button>
            ))}
          </div>
          {found.rows.length ? (
            <ul className="space-y-3" data-testid="setu-registrations">
              {found.rows.map((row) => (
                <Row key={row.id} row={row} slug={slug} />
              ))}
            </ul>
          ) : (
            <p className="text-text">{t(status ? "registrations.noneHere" : "registrations.none")}</p>
          )}
        </>
      )}
    </Part>
  );
}

function Share({ slug, name }: { slug: string; name: string }) {
  const t = useTranslations("setu.registrations");
  const prefix = useLocale() === "hi" ? "/hi" : "";
  const url = `${window.location.origin}${prefix}/institute/${slug}`; // rendered after a click only
  return (
    <section
      aria-label={t("share")}
      className={cardClasses({ variant: "muted", className: "max-w-xl space-y-4 p-5" })}
      data-testid="setu-share"
    >
      <p className="text-text">{t("shareBody")}</p>
      <ShareLink url={url} text={t("whatsappText", { institute: name, url })} />
    </section>
  );
}

function Row({ row, slug }: { row: RegistrationRow; slug: string }) {
  const t = useTranslations("setu.registrations");
  const day = useDay();
  return (
    <li className={cardClasses({ className: "flex flex-wrap items-center justify-between gap-4 p-5" })}>
      <div className="min-w-0 space-y-1">
        <p className="font-semibold break-words text-text">{row.name}</p>
        <p className="text-sm text-muted">
          {row.course_name} · {day(row.sent, true)}
        </p>
        <p className="flex flex-wrap gap-2">
          <RegistrationBadge status={row.status} />
          {row.forgotten ? <Badge variant="danger">{t("forgotten")}</Badge> : null}
        </p>
      </div>
      <Link
        href={
          row.student
            ? `/institute/work/${slug}/students/${row.student}`
            : `/institute/work/${slug}/registrations/${row.id}`
        }
        prefetch={false}
        className={buttonClasses({ variant: "outline" })}
        aria-label={t("openNamed", { name: row.name })}
      >
        {t("open")}
      </Link>
    </li>
  );
}
