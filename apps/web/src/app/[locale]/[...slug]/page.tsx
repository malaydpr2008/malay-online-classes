import { Hourglass } from "lucide-react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { buttonClasses } from "@/components/ui/button";
import { findUpcomingRoute, UPCOMING_ROUTES, type UpcomingRoute } from "@/config/upcoming-routes";
import { Link } from "@/i18n/navigation";
import { type Locale, routing } from "@/i18n/routing";
import { localeAlternates } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale; slug: string[] }> };

// Only the listed upcoming sections exist; every other path is a 404 (rendered by [locale]/not-found).
export const dynamicParams = false;

export function generateStaticParams() {
  return routing.locales.flatMap((locale) =>
    UPCOMING_ROUTES.map((route) => ({ locale, slug: route.path.slice(1).split("/") })),
  );
}

async function sectionLabel(locale: Locale, route: UpcomingRoute): Promise<string> {
  const t = await getTranslations({ locale, namespace: route.label.namespace });
  return t(route.label.key);
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, slug } = await params;
  const route = findUpcomingRoute(`/${slug.join("/")}`);
  if (!route) return {};
  return { title: await sectionLabel(locale, route), alternates: localeAlternates(route.path, locale) };
}

/** "Coming soon" for sections that are linked from the shell but not built yet; 404 for anything else. */
export default async function UpcomingSectionPage({ params }: Props) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const route = findUpcomingRoute(`/${slug.join("/")}`);
  if (!route) notFound();

  const t = await getTranslations("comingSoon");
  const section = await sectionLabel(locale, route);

  return (
    <section
      data-testid="coming-soon"
      className="mx-auto flex max-w-2xl flex-col items-center px-4 py-20 text-center sm:px-6 md:py-28"
    >
      <span className="grid size-14 place-items-center rounded-xl bg-accent-soft text-text shadow-sm">
        <Hourglass aria-hidden="true" className="size-7" />
      </span>
      <p className="mt-6 text-sm font-semibold tracking-wide text-muted uppercase">{t("eyebrow")}</p>
      <h1 className="mt-2 text-3xl font-bold text-text md:text-4xl">{t("title", { section })}</h1>
      <p className="mt-4 text-lg text-muted">{t("body")}</p>
      <Link href="/" className={buttonClasses({ variant: "primary", size: "lg", className: "mt-8" })}>
        {t("backHome")}
      </Link>
    </section>
  );
}
