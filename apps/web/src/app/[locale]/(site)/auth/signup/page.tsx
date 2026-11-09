import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AuthCard } from "@/components/auth/AuthCard";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { SignupForm } from "@/components/auth/forms";
import { SocialButtons } from "@/components/auth/social";
import type { Locale } from "@/i18n/routing";
import { localeAlternates } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "auth.signup" });
  return { title: t("title"), robots: { index: false }, alternates: localeAlternates("/auth/signup", locale) };
}

export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("auth.signup");
  return (
    <AuthCard title={t("title")} subtitle={t("subtitle")}>
      <AuthMessages>
        <Suspense>
          <SocialButtons />
          <SignupForm />
        </Suspense>
      </AuthMessages>
    </AuthCard>
  );
}
