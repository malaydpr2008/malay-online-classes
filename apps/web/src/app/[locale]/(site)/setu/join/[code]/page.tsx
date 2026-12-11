import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { JoinPage } from "@/components/setu/JoinPage";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale; code: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  // the address is the key: no other site may see it
  return { title: t("join.title"), robots: { index: false }, referrer: "no-referrer" };
}

export default async function Page({ params }: Props) {
  const { locale, code } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["me", "setu"]}>
      <AccountShell>
        <JoinPage code={code.slice(0, 20)} />
      </AccountShell>
    </AuthMessages>
  );
}
