import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Metadata } from "next";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { pageMetadata } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale }> };

const PARTS = ["reach", "organise", "documents"] as const;
const STEPS = ["step1", "step2", "step3"] as const;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setuAbout" });
  // not in search engines before applications open to everybody (slice 031)
  return pageMetadata({
    locale,
    path: "/institute/for-institutes",
    title: t("title"),
    description: t("description"),
    noindex: true,
  });
}

/** What the institute service (formerly Vidya Setu) is, for the people who run an institute (slice 024). */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "setuAbout" });
  return (
    <div className="mx-auto w-full max-w-5xl space-y-12 px-4 py-12 sm:px-6">
      <header className="max-w-3xl space-y-4">
        <p className="text-sm font-semibold text-muted">{t("eyebrow")}</p>
        <h1 className="text-4xl leading-tight font-bold text-balance text-text">{t("title")}</h1>
        <p className="text-lg text-text">{t("lead")}</p>
        <Link href="/institute/work" prefetch={false} className={buttonClasses({ size: "lg" })}>
          {t("apply")}
        </Link>
        <p className="text-sm text-muted">{t("soon")}</p>
      </header>
      <section aria-labelledby="parts" className="space-y-5">
        <h2 id="parts" className="text-2xl font-bold text-text">
          {t("partsTitle")}
        </h2>
        <ul className="grid gap-5 md:grid-cols-3">
          {PARTS.map((part) => (
            <li key={part} className={cardClasses({ className: "space-y-2 p-6" })}>
              <h3 className="text-lg font-semibold text-text">{t(part)}</h3>
              <p className="text-text">{t(`${part}Body`)}</p>
            </li>
          ))}
        </ul>
      </section>
      <section aria-labelledby="steps" className="max-w-3xl space-y-4">
        <h2 id="steps" className="text-2xl font-bold text-text">
          {t("stepsTitle")}
        </h2>
        <ol className="list-decimal space-y-2 ps-6 text-text marker:font-semibold">
          {STEPS.map((step) => (
            <li key={step}>{t(step)}</li>
          ))}
        </ol>
      </section>
      <section className={cardClasses({ variant: "muted", className: "max-w-3xl space-y-2 p-6" })}>
        <h2 className="text-xl font-semibold text-text">{t("safeTitle")}</h2>
        <p className="text-text">{t("safeBody")}</p>
      </section>
    </div>
  );
}
