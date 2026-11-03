"use client";

import { Languages } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { usePathname } from "@/i18n/navigation";
import { LOCALE_COOKIE, LOCALE_COOKIE_MAX_AGE, type Locale } from "@/i18n/routing";

function rememberLocale(locale: Locale) {
  document.cookie = `${LOCALE_COOKIE}=${locale}; path=/; max-age=${LOCALE_COOKIE_MAX_AGE}; samesite=lax`;
}

/**
 * Link to the current page in `locale` that also remembers the choice (so "/" won't redirect back).
 * A plain link to the final URL: the language changes <html lang>, so it is a full page load anyway,
 * and next-intl's Link would point English at "/en/…" (a redirect hop) to reset its own cookie.
 */
export function LocaleSwitchLink({
  locale,
  className,
  children,
  ...rest
}: {
  locale: Locale;
  className?: string;
  children: ReactNode;
  "aria-label"?: string;
}) {
  const pathname = usePathname();
  return (
    <a
      href={locale === "en" ? pathname : `/${locale}${pathname === "/" ? "" : pathname}`}
      hrefLang={locale}
      lang={locale}
      onClick={() => rememberLocale(locale)}
      className={className}
      {...rest}
    >
      {children}
    </a>
  );
}

/** Switches to the same page in the other language and remembers the choice for a year. */
export function LanguageToggle({ className = "" }: { className?: string }) {
  const t = useTranslations("language");
  const other: Locale = (useLocale() as Locale) === "en" ? "hi" : "en";

  return (
    <LocaleSwitchLink
      locale={other}
      aria-label={t("switchTo")}
      className={`inline-flex min-h-11 items-center gap-2 rounded-md px-3 text-sm font-semibold text-text hover:bg-surface-2 ${className}`}
    >
      <Languages aria-hidden="true" className="size-4 text-muted" />
      {t(other)}
    </LocaleSwitchLink>
  );
}
