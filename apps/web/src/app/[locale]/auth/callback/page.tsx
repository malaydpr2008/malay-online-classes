import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AuthCard } from "@/components/auth/AuthCard";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { SocialCallback } from "@/components/auth/social";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "auth.social" });
  return { title: t("title"), robots: { index: false } };
}

/** Return point of social sign-in (allauth redirects here; ?error=… on failure). */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("auth.social");
  return (
    <AuthCard title={t("title")}>
      <AuthMessages>
        <Suspense>
          <SocialCallback />
        </Suspense>
      </AuthMessages>
    </AuthCard>
  );
}
