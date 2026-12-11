import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { ProfileDetails } from "@/components/account/ProfileDetails";
import { ProfileForm } from "@/components/account/ProfileForm";
import { SetuCard } from "@/components/account/SetuCard";
import { TelegramCard } from "@/components/account/TelegramCard";
import { AuthMessages } from "@/components/auth/AuthMessages";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "me" });
  return { title: t("profile.title"), robots: { index: false } };
}

export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me"]}>
      <AccountShell>
        <ProfileForm />
        <TelegramCard />
        <SetuCard />
        <ProfileDetails />
      </AccountShell>
    </AuthMessages>
  );
}
