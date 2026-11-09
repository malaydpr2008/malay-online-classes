import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { MySuggestions } from "@/components/qa/client/MySuggestions";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "qa" });
  return { title: t("myQuestions"), robots: { index: false } };
}

/** The learner's suggested questions and their status (007 FR-014). Signed-in only (AccountShell). */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me", "qa"]}>
      <AccountShell>
        <MySuggestions />
      </AccountShell>
    </AuthMessages>
  );
}
