import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { InvitationPage } from "@/components/setu/InvitationPage";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale; token: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  // the address is the key: no other site may see it
  return { title: t("invite.title"), robots: { index: false }, referrer: "no-referrer" };
}

export default async function Page({ params }: Props) {
  const { locale, token } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me", "setu"]}>
      <AccountShell>
        <InvitationPage token={token} />
      </AccountShell>
    </AuthMessages>
  );
}
