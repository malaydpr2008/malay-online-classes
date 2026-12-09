import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { TelegramConnect } from "@/components/account/TelegramConnect";
import { AuthMessages } from "@/components/auth/AuthMessages";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "me" });
  return { title: t("telegram.title"), robots: { index: false } };
}

/** Connect Telegram, its updates switch and Disconnect (slice 020); optional, reached from the card on /me. */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me"]}>
      <AccountShell>
        <TelegramConnect />
      </AccountShell>
    </AuthMessages>
  );
}
