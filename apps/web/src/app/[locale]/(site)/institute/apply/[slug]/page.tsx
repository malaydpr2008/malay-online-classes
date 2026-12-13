import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { ApplyForm } from "@/components/setu/ApplyForm";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale; slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  return { title: t("apply.againTitle"), robots: { index: false } };
}

/** The applicant's own application, to see or correct until it is approved. */
export default async function Page({ params }: Props) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me", "setu"]}>
      <AccountShell>
        <ApplyForm slug={slug} />
      </AccountShell>
    </AuthMessages>
  );
}
