import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { SiteFlowCard } from "@/components/auth/SiteFlowCard";
import { SocialCallback } from "@/components/auth/social";
import type { Locale } from "@/i18n/routing";

type Props = {
  params: Promise<{ locale: Locale }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "auth.social" });
  return { title: t("title"), robots: { index: false } };
}

/** Return point of social sign-in (allauth redirects here; ?error=… on failure). */
export default async function Page({ params, searchParams }: Props) {
  const [{ locale }, search] = await Promise.all([params, searchParams]);
  setRequestLocale(locale);
  const t = await getTranslations("auth.social");
  return (
    <SiteFlowCard locale={locale} path="/auth/callback" search={search} title={t("title")}>
      <AuthMessages>
        <Suspense>
          <SocialCallback />
        </Suspense>
      </AuthMessages>
    </SiteFlowCard>
  );
}
