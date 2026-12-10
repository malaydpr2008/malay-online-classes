"use client";

import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import { useMe } from "./AccountShell";

/** The way to `/me/telegram`, only for members Telegram is offered to (slice 020 FR-002, FR-003). */
export function TelegramCard() {
  const t = useTranslations("me.telegram");
  const { me } = useMe();
  if (!me.telegram_available) return null;
  return (
    <section
      aria-labelledby="telegram-card-title"
      className={cardClasses({ className: "mt-10 max-w-xl space-y-3 p-5" })}
      data-telegram-card
    >
      <h2 id="telegram-card-title" className="text-xl font-semibold text-text">
        {t("title")}
      </h2>
      <p className="text-muted">{t("cardBody")}</p>
      <Link href="/me/telegram" prefetch={false} className={buttonClasses({ variant: "outline" })}>
        {t("cardOpen")}
      </Link>
    </section>
  );
}
