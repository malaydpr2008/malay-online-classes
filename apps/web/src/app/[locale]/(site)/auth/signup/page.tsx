import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Suspense } from "react";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { SiteFlowCard } from "@/components/auth/SiteFlowCard";
import { SignupForm } from "@/components/auth/forms";
import { SocialButtons } from "@/components/auth/social";
import type { Locale } from "@/i18n/routing";
import { localeAlternates } from "@/lib/seo";

type Props = {
  params: Promise<{ locale: Locale }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "auth.signup" });
  return { title: t("title"), robots: { index: false }, alternates: localeAlternates("/auth/signup", locale) };
}

export default async function Page({ params, searchParams }: Props) {
  const [{ locale }, search] = await Promise.all([params, searchParams]);
  setRequestLocale(locale);
  const t = await getTranslations("auth.signup");
  return (
    <SiteFlowCard
      locale={locale}
      path="/auth/signup"
      search={search}
      title={t("title")}
      subtitle={t("subtitle")}
      kind="signup"
    >
      <AuthMessages>
        <Suspense>
          <SocialButtons />
          <SignupForm />
        </Suspense>
      </AuthMessages>
    </SiteFlowCard>
  );
}
