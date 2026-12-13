"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import { getRegistrations } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Part } from "./parts";

const HIDDEN = "setu-first-steps-hidden:";

/**
 * `/institute/work/{slug}`: the day's work as big buttons, by role (026a), then the first steps of a new institute until the head
 * hides them. The buttons only follow the roles the API gave; the API decides again on every page behind them.
 */
export function Overview() {
  const t = useTranslations("setu.overview");
  const { institute, isHead, isDesk, mayDesk } = useInstitute();
  const { slug, roles } = institute;
  const [waiting, setWaiting] = useState(0);
  // never drawn on the server: InstituteShell renders its pages only after the browser has the institute
  const [hidden, setHidden] = useState(() => localStorage.getItem(HIDDEN + slug) === "1");

  useEffect(() => {
    if (isDesk) void getRegistrations(slug).then(({ data }) => setWaiting(data?.counts.new ?? 0));
  }, [slug, isDesk]);

  const base = `/institute/work/${slug}`;
  const teaches = roles.includes("teacher");
  const work = [
    { key: "attendance", href: `${base}/today`, show: isDesk || teaches },
    { key: "receipt", href: `${base}/documents/new`, show: mayDesk },
    { key: "student", href: `${base}/students/new`, show: mayDesk },
    { key: "registrations", href: `${base}/registrations`, show: isDesk },
    { key: "papers", href: `${base}/students`, show: isDesk },
    { key: "batches", href: `${base}/courses`, show: teaches && !isDesk },
    { key: "page", href: `${base}/page`, show: isHead || roles.includes("page_manager") },
  ] as const;
  const mine = work.filter(({ show }) => show);

  const steps = [
    { key: "invite", href: `${base}/people` },
    { key: "course", href: `${base}/courses` },
    { key: "send", href: `${base}/registrations` },
    { key: "details", href: `${base}/details` },
    { key: "page", href: `${base}/page` },
  ] as const;

  function hide() {
    localStorage.setItem(HIDDEN + slug, "1");
    setHidden(true);
  }

  return (
    <Part title={t("title")}>
      {mine.length ? (
        <section aria-labelledby="todays-work" className="space-y-4">
          <h3 id="todays-work" className="text-lg font-semibold text-text">
            {t("workTitle")}
          </h3>
          <ul className="grid gap-3 sm:grid-cols-2">
            {mine.map(({ key, href }) => (
              <li key={key}>
                <Link
                  href={href}
                  prefetch={false}
                  className={buttonClasses({
                    size: "lg",
                    variant: key === "attendance" ? "primary" : "outline",
                    className: "min-h-14 w-full justify-between text-lg",
                  })}
                >
                  <span>{t(`work.${key}`)}</span>{" "}
                  {key === "registrations" && waiting ? (
                    <span className="rounded-full bg-accent px-2.5 py-0.5 text-sm text-on-accent">
                      {t("newCount", { count: waiting })}
                    </span>
                  ) : null}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {isHead && !hidden ? (
        <section aria-labelledby="first-steps" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 id="first-steps" className="text-lg font-semibold text-text">
              {t("firstTitle")}
            </h3>
            <Button variant="ghost" onClick={hide}>
              {t("hide")}
            </Button>
          </div>
          <ul className="grid gap-4 sm:grid-cols-2">
            {steps.map(({ key, href }) => (
              <li key={key} className={cardClasses({ className: "flex flex-col items-start gap-3 p-5" })}>
                <p className="font-semibold text-text">{t(key)}</p>
                <p className="flex-1 text-muted">{t(`${key}Body`)}</p>
                <Link
                  href={href}
                  prefetch={false}
                  className={buttonClasses({ variant: "outline" })}
                  aria-label={`${t("go")}: ${t(key)}`}
                >
                  {t("go")}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </Part>
  );
}
