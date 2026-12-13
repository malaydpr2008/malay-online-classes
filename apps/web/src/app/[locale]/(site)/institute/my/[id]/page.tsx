import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { AccountShell } from "@/components/account/AccountShell";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { MyRegistration } from "@/components/setu/MyRegistration";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale; id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  return { title: t("mine.correctTitle"), robots: { index: false } };
}

export default async function Page({ params }: Props) {
  const { locale, id } = await params;
  setRequestLocale(locale);
  if (!/^\d+$/.test(id)) notFound();
  return (
    <AuthMessages extra={["me", "setu"]}>
      <AccountShell>
        <MyRegistration id={Number(id)} />
      </AccountShell>
    </AuthMessages>
  );
}
