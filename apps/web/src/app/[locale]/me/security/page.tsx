import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AccountShell } from "@/components/account/AccountShell";
import { ConnectedAccounts, PasswordSection } from "@/components/account/SecurityPanel";
import { TwoFactorSection } from "@/components/account/TwoFactor";
import { AuthMessages } from "@/components/auth/AuthMessages";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "me" });
  return { title: t("security.title"), robots: { index: false } };
}

export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me"]}>
      <AccountShell>
        <div className="space-y-12">
          {/* reads ?setup=2fa&next=… (staff sent here by the admin) */}
          <Suspense>
            <TwoFactorSection />
          </Suspense>
          <PasswordSection />
          <ConnectedAccounts />
        </div>
      </AccountShell>
    </AuthMessages>
  );
}
