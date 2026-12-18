import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import type { Locale } from "@/i18n/routing";
import { getSite, siteClientId } from "@/lib/sites";
import { AuthCard } from "./AuthCard";

type Search = Record<string, string | string[] | undefined>;

/**
 * An auth page's card. When `next` is the shared sign-in's authorize address (slice 026g, FR-005),
 * the page names the requesting site, offers the other language, carries the terms line, and
 * `data-plain-screen` hides the site's menus (one rule in globals.css). Otherwise: the usual card.
 */
export async function SiteFlowCard({
  locale,
  path,
  search,
  title,
  subtitle,
  kind = "signin",
  children,
}: {
  locale: Locale;
  path: string;
  search: Search;
  title: string;
  subtitle?: string;
  kind?: "signin" | "signup";
  children: ReactNode;
}) {
  const clientId = siteClientId(search.next);
  if (!clientId) {
    return (
      <AuthCard title={title} subtitle={subtitle}>
        {children}
      </AuthCard>
    );
  }
  const t = await getTranslations({ locale, namespace: "auth.site" });
  const site = (await getSite(clientId))?.name ?? t("unknown");
  const other: Locale = locale === "hi" ? "en" : "hi";
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(search)) {
    for (const one of Array.isArray(value) ? value : value === undefined ? [] : [value]) query.append(key, one);
  }
  const switchHref = `${other === "en" ? "" : `/${other}`}${path}?${query.toString()}`;
  return (
    <div data-plain-screen="">
      <div className="mx-auto flex w-full max-w-md justify-end px-4 pt-4">
        <a href={switchHref} hrefLang={other} lang={other} className="min-h-11 py-2 text-sm font-semibold underline">
          {t("switchLanguage")}
        </a>
      </div>
      <AuthCard title={t(kind === "signup" ? "signupTitle" : "title", { site })} subtitle={t("subtitle")}>
        {children}
        <p className="mt-6 text-sm text-muted">{t("terms")}</p>
      </AuthCard>
    </div>
  );
}
