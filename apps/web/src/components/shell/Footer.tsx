import { useTranslations } from "next-intl";
import { PRIMARY_NAV } from "@/config/nav";
import { Link } from "@/i18n/navigation";
import { DevStatus } from "@moc/dev-status";
import { LocaleSwitchLink } from "./LanguageToggle";
import { Wordmark } from "./Wordmark";

export function Footer() {
  const t = useTranslations();
  const year = new Date().getFullYear();

  return (
    <footer className="mt-16 border-t border-border bg-surface">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-[2fr_1fr_1fr]">
        <div className="space-y-3">
          <Wordmark />
          <p className="max-w-sm text-sm text-muted">{t("footer.about")}</p>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-semibold text-text">{t("footer.explore")}</h2>
          <ul className="space-y-1 text-sm">
            {PRIMARY_NAV.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="inline-flex min-h-11 items-center text-muted hover:text-text md:min-h-8"
                >
                  {t(`nav.${item.labelKey}`)}
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-semibold text-text">{t("footer.followUs")}</h2>
          {/* Social links are placeholders until the official accounts are configured (slice 008/009). */}
          <ul className="space-y-2 text-sm text-muted">
            <li>{t("footer.social.whatsapp")}</li>
            <li>{t("footer.social.facebook")}</li>
            <li>{t("footer.social.youtube")}</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-5 text-sm text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <p>{t("footer.rights", { year })}</p>
            <Link href="/legal/terms" className="inline-flex min-h-11 items-center hover:text-text">
              {t("common.terms")}
            </Link>
            <Link href="/legal/privacy" className="inline-flex min-h-11 items-center hover:text-text">
              {t("common.privacy")}
            </Link>
          </div>
          <div className="flex items-center gap-4">
            {/* resolves to the real badge only when NEXT_PUBLIC_SHOW_DEV_STATUS=true (next.config.ts) */}
            <DevStatus />
            <nav aria-label={t("language.label")} className="flex gap-3">
              <LocaleSwitchLink locale="en" className="inline-flex min-h-11 items-center hover:text-text">
                {t("language.en")}
              </LocaleSwitchLink>
              <LocaleSwitchLink locale="hi" className="inline-flex min-h-11 items-center hover:text-text">
                {t("language.hi")}
              </LocaleSwitchLink>
            </nav>
          </div>
        </div>
      </div>
    </footer>
  );
}
