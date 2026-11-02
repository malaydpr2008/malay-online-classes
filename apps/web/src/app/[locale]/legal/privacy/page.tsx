import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { localeAlternates } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale }> };
const VERSION = process.env.LEGAL_PRIVACY_VERSION ?? "0.1";

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "legal.privacy" });
  return { title: t("title"), alternates: localeAlternates("/legal/privacy", locale) };
}

/** Versioned placeholder text (spec FR-023); final legal wording is supplied before launch. */
export default async function LegalPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("legal");
  return (
    <article className="mx-auto max-w-2xl px-4 py-12 sm:px-6">
      <p className="rounded-md border border-warning/40 bg-warning/10 px-4 py-2 text-sm text-text">
        {t("draftNotice")}
      </p>
      <h1 className="mt-6 text-3xl font-bold text-text">{t("privacy.title")}</h1>
      <p className="mt-2 text-sm text-muted">{t("version", { version: VERSION })}</p>
      <div className="mt-6 space-y-4 text-text">
        <p>{t("privacy.p1")}</p>
        <p>{t("privacy.p2")}</p>
        <p>{t("privacy.p3")}</p>
        <p>{t("privacy.p4")}</p>
      </div>
    </article>
  );
}
