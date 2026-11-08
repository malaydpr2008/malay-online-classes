import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { SuggestionForm } from "@/components/qa/client/SuggestionForm";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "qa" });
  return { title: t("formTitle"), robots: { index: false, follow: true } };
}

/** "Ask a question" (007 US3). The form is the only client code on this route (research R14). */
export default async function AskPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("qa");
  return (
    <div className="mx-auto max-w-2xl px-4 py-10 sm:px-6">
      <nav aria-label={t("breadcrumb")} className="mb-3 text-sm text-muted">
        <Link href="/answers" className="underline-offset-4 hover:underline">
          {t("breadcrumb")}
        </Link>
      </nav>
      <h1 className="mb-6 text-3xl font-bold text-text">{t("formTitle")}</h1>
      <AuthMessages extra={["qa"]}>
        <SuggestionForm />
      </AuthMessages>
    </div>
  );
}
