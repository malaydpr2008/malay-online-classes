import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { CheckPaper } from "@/components/check/CheckPaper";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale; code: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "check" });
  return { title: t("title"), robots: { index: false } };
}

/** What the QR on a paper opens (slice 026 US2). The answer is asked by the browser, see `CheckPaper`. */
export default async function Page({ params }: Props) {
  const { locale, code } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "check" });
  return (
    <AuthMessages extra={["check"]}>
      <section className="mx-auto w-full max-w-3xl space-y-4 px-4 py-10 sm:px-6">
        <h1 className="text-3xl font-bold text-text">{t("title")}</h1>
        <CheckPaper code={code.replace(/[^0-9a-z-]/gi, "").slice(0, 20)} />
      </section>
    </AuthMessages>
  );
}
