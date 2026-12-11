"use client";

import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import { useInstitute } from "./InstituteShell";
import { Part } from "./parts";

/** `/setu/{slug}`: the first steps of a new institute; "Today" grows here with the next slices. */
export function Overview() {
  const t = useTranslations("setu.overview");
  const { institute, isHead } = useInstitute();
  const steps = [
    { key: "invite", href: `/setu/${institute.slug}/people` },
    { key: "details", href: `/setu/${institute.slug}/details` },
  ] as const;
  return (
    <Part title={t("title")}>
      {isHead ? (
        <section aria-labelledby="first-steps" className="space-y-4">
          <h3 id="first-steps" className="text-lg font-semibold text-text">
            {t("firstTitle")}
          </h3>
          <ul className="grid gap-4 sm:grid-cols-2">
            {steps.map(({ key, href }) => (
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
