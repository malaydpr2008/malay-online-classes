import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { RegisterPage } from "@/components/setu/RegisterPage";
import type { Locale } from "@/i18n/routing";
import { serverApi } from "@/lib/api";
import { getCentre } from "@/lib/institute-centre";

type Props = { params: Promise<{ locale: Locale }> };

// Always fresh: the form reads the open institute (courses) as it is now, like `/institute/{slug}`.
export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  return { title: t("register.title"), robots: { index: false } };
}

/** Shreeji Tutorials' own centre takes registrations here, opened from the door on /institute (slice 026c US2). */
export default async function Page({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const centre = await getCentre();
  if (!centre?.registration_open) notFound();
  const institute = await serverApi({ fetch: (request) => fetch(request, { cache: "no-store" }) })
    .GET("/api/v1/setu/open/{slug}/", { params: { path: { slug: centre.slug } } })
    .then(({ data }) => data ?? ("failed" as const))
    .catch(() => "failed" as const);
  return (
    <AuthMessages extra={["setu"]}>
      <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
        <RegisterPage slug={centre.slug} institute={institute} formOnly />
      </div>
    </AuthMessages>
  );
}
