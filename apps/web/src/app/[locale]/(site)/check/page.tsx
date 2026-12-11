import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { CheckPaper } from "@/components/check/CheckPaper";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "check" });
  return { title: t("title"), robots: { index: false } };
}

/** Type the code of a printed paper (slice 026 US2). */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "check" });
  return (
    <AuthMessages extra={["check"]}>
      <section className="mx-auto w-full max-w-3xl space-y-4 px-4 py-10 sm:px-6">
        <h1 className="text-3xl font-bold text-text">{t("title")}</h1>
        <p className="max-w-prose text-muted">{t("intro")}</p>
        <CheckPaper />
      </section>
    </AuthMessages>
  );
}
