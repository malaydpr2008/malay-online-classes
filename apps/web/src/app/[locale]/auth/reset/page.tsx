import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AuthCard } from "@/components/auth/AuthCard";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { ResetForm } from "@/components/auth/forms";
import type { Locale } from "@/i18n/routing";
import { localeAlternates } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "auth.reset" });
  return { title: t("title"), robots: { index: false }, alternates: localeAlternates("/auth/reset", locale) };
}

export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("auth.reset");
  return (
    <AuthCard title={t("title")}>
      <AuthMessages>
        <Suspense>
          <ResetForm />
        </Suspense>
      </AuthMessages>
    </AuthCard>
  );
}
