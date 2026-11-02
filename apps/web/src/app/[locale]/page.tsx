import { ArrowRight, HeartHandshake, Languages, LayoutList, Sparkles } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { buttonClasses } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { localeAlternates } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "home" });
  return {
    title: t("metaTitle"),
    description: t("metaDescription"),
    alternates: localeAlternates("/", locale),
  };
}

const HIGHLIGHTS = [
  { key: "free", Icon: HeartHandshake },
  { key: "bilingual", Icon: Languages },
  { key: "structured", Icon: LayoutList },
] as const;

// Placeholder home (slice 000). Becomes a CMS-composed page in slice 002.
// Server component only — the LCP element is the headline text, no client JS above the fold.
export default async function HomePage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("home");

  return (
    <>
      <section className="relative isolate overflow-hidden">
        <div
          aria-hidden="true"
          className="absolute inset-0 -z-10 bg-[radial-gradient(60rem_30rem_at_85%_-10%,var(--color-accent-soft),transparent_60%),radial-gradient(50rem_30rem_at_-10%_10%,var(--color-surface-2),transparent_60%)]"
        />
        <div className="mx-auto max-w-6xl px-4 pt-14 pb-16 sm:px-6 md:pt-24 md:pb-24">
          <p className="inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-sm font-medium text-muted shadow-sm">
            <Sparkles aria-hidden="true" className="size-4 text-accent" />
            {t("eyebrow")}
          </p>
          <h1 className="mt-6 max-w-3xl text-4xl font-extrabold text-text md:text-5xl">{t("heroTitle")}</h1>
          <p className="mt-5 max-w-2xl text-lg text-muted">{t("heroSubtitle")}</p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <Link href="/courses" className={buttonClasses({ variant: "accent", size: "lg" })}>
              {t("ctaBrowse")}
              <ArrowRight aria-hidden="true" className="size-5" />
            </Link>
            <Link href="/institute" className={buttonClasses({ variant: "outline", size: "lg" })}>
              {t("ctaInstitute")}
            </Link>
          </div>
        </div>
      </section>

      <section aria-labelledby="highlights" className="mx-auto max-w-6xl px-4 sm:px-6">
        <h2 id="highlights" className="sr-only">
          {t("eyebrow")}
        </h2>
        <ul className="grid gap-4 md:grid-cols-3">
          {HIGHLIGHTS.map(({ key, Icon }) => (
            <li key={key} className="rounded-lg border border-border bg-surface p-6 shadow-sm">
              <span className="grid size-11 place-items-center rounded-md bg-accent-soft text-text">
                <Icon aria-hidden="true" className="size-5" />
              </span>
              <h3 className="mt-4 text-lg font-semibold text-text">{t(`highlights.${key}Title`)}</h3>
              <p className="mt-2 text-sm text-muted">{t(`highlights.${key}Body`)}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="mx-auto mt-10 max-w-6xl px-4 sm:px-6">
        <p className="rounded-lg border border-dashed border-border bg-surface-2 px-6 py-5 text-center text-base text-muted">
          {t("comingSoonStrip")}
        </p>
      </section>
    </>
  );
}
