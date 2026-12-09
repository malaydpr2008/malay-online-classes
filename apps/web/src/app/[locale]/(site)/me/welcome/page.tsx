import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { PhoneWelcome } from "@/components/account/PhoneWelcome";
import { AuthMessages } from "@/components/auth/AuthMessages";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "me" });
  return { title: t("welcome.title"), robots: { index: false } };
}

/** "Add your phone number" (slice 019 US1): opened from the phone card in the site shell. */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me"]}>
      <AccountShell>
        <PhoneWelcome />
      </AccountShell>
    </AuthMessages>
  );
}
