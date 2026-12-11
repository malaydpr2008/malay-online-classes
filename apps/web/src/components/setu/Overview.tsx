"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import { getRegistrations } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Part } from "./parts";

/** `/setu/{slug}`: what waits, and the first steps of a new institute; "Today" grows here with the next slices. */
export function Overview() {
  const t = useTranslations("setu.overview");
  const { institute, isHead, isDesk } = useInstitute();
  const { slug } = institute;
  const [waiting, setWaiting] = useState(0);

  useEffect(() => {
    if (isDesk) void getRegistrations(slug).then(({ data }) => setWaiting(data?.counts.new ?? 0));
  }, [slug, isDesk]);

  const steps = [
    { key: "invite", href: `/setu/${institute.slug}/people` },
    { key: "course", href: `/setu/${institute.slug}/courses` },
    { key: "send", href: `/setu/${institute.slug}/registrations` },
    { key: "details", href: `/setu/${institute.slug}/details` },
    { key: "page", href: `/setu/${institute.slug}/page` },
  ] as const;
  const mine = isHead ? steps : steps.filter(({ key }) => key === "page" && institute.roles.includes("page_manager"));
  return (
    <Part title={t("title")}>
      {waiting ? (
        <section className={cardClasses({ className: "flex flex-wrap items-center justify-between gap-4 p-5" })}>
          <p className="text-lg font-semibold text-text">{t("newRegistrations", { count: waiting })}</p>
          <Link href={`/setu/${slug}/registrations`} prefetch={false} className={buttonClasses()}>
            {t("look")}
          </Link>
        </section>
      ) : null}
      {mine.length ? (
        <section aria-labelledby="first-steps" className="space-y-4">
          <h3 id="first-steps" className="text-lg font-semibold text-text">
            {t("firstTitle")}
          </h3>
          <ul className="grid gap-4 sm:grid-cols-2">
            {mine.map(({ key, href }) => (
              <li key={key} className={cardClasses({ className: "flex flex-col items-start gap-3 p-5" })}>
                <p className="font-semibold text-text">{t(key)}</p>
                <p className="flex-1 text-sm text-muted">{t(`${key}Body`)}</p>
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
      <section className={cardClasses({ variant: "muted", className: "space-y-2 p-5" })}>
        <h3 className="text-lg font-semibold text-text">{t("soonTitle")}</h3>
        <p className="max-w-prose text-text">{t("soonBody")}</p>
      </section>
    </Part>
  );
}
