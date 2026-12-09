import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { MyLearning } from "@/components/progress/MyLearning";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "nav" });
  return { title: t("myLearning"), robots: { index: false } };
}

/** In progress, Completed, Saved and Paths (005 FR-020). Signed-in only (AccountShell). */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me", "learning", "course", "duration", "cms.languageBadge"]}>
      <AccountShell>
        <MyLearning />
      </AccountShell>
    </AuthMessages>
  );
}
