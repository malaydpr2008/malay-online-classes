import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { ConsentHistory, DataExportSection, DeleteAccountSection } from "@/components/account/PrivacyPanel";
import { AuthMessages } from "@/components/auth/AuthMessages";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "me" });
  return { title: t("privacy.title"), robots: { index: false } };
}

export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me"]}>
      <AccountShell>
        <div className="space-y-12">
          <ConsentHistory />
          <DataExportSection />
          <DeleteAccountSection />
        </div>
      </AccountShell>
    </AuthMessages>
  );
}
