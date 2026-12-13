"use client";

import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import { useMe } from "./AccountShell";

/** The way to the institute service (formerly Vidya Setu), for those who may open an institute or are in one (slice 024 FR-001). */
export function SetuCard() {
  const t = useTranslations("me.setu");
  const { me } = useMe();
  if (!me.setu_available) return null;
  return (
    <section
      aria-labelledby="setu-card-title"
      className={cardClasses({ className: "mt-10 max-w-xl space-y-3 p-5" })}
      data-setu-card
    >
      <h2 id="setu-card-title" className="text-xl font-semibold text-text">
        {t("title")}
      </h2>
      <p className="text-muted">{t("cardBody")}</p>
      <Link href="/institute/work" prefetch={false} className={buttonClasses({ variant: "outline" })}>
        {t("cardOpen")}
      </Link>
    </section>
  );
}
