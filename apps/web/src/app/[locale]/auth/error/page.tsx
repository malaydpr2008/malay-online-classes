import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AuthCard } from "@/components/auth/AuthCard";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { SocialError } from "@/components/auth/social";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "auth.social" });
  return { title: t("errorTitle"), robots: { index: false } };
}

/** Social sign-in failed or was cancelled (HEADLESS_FRONTEND_URLS socialaccount_login_error). */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("auth.social");
  return (
    <AuthCard title={t("errorTitle")}>
      <AuthMessages>
        <Suspense>
          <SocialError />
        </Suspense>
      </AuthMessages>
    </AuthCard>
  );
}
