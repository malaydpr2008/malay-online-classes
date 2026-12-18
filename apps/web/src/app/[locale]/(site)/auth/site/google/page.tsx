import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { ProviderHandoff } from "@/components/auth/ProviderHandoff";
import type { Locale } from "@/i18n/routing";
import { siteClientId } from "@/lib/sites";

type Props = {
  params: Promise<{ locale: Locale }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

const PROVIDERS = new Set(["google", "dummy"]); // the API decides which may be asked for (R3)

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "auth.site" });
  return { title: t("openingGoogle"), robots: { index: false } };
}

/** Another site's "Continue with Google" (slice 026g, FR-004): straight on to the provider. */
export default async function Page({ params, searchParams }: Props) {
  const [{ locale }, search] = await Promise.all([params, searchParams]);
  setRequestLocale(locale);
  const next = typeof search.next === "string" ? search.next : "";
  const provider = typeof search.provider === "string" ? search.provider : "";
  const prefix = locale === "en" ? "" : `/${locale}`;
  if (!siteClientId(next) || !PROVIDERS.has(provider)) redirect(`${prefix}/auth/login`);
  const t = await getTranslations("auth.site");
  return (
    <section data-plain-screen="" className="mx-auto flex min-h-[60vh] w-full max-w-md items-center px-4 py-16">
      <div className="w-full">
        <ProviderHandoff
          provider={provider}
          callback={`${prefix}/auth/callback?next=${encodeURIComponent(next)}`}
          label={t("openingGoogle")}
          button={t("continue")}
        />
      </div>
    </section>
  );
}
