import { cache } from "react";
import type { Metadata } from "next";
import type { Schemas } from "@moc/api-client";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AuthMessages } from "@/components/auth/AuthMessages";
import { RegisterPage } from "@/components/setu/RegisterPage";
import type { Locale } from "@/i18n/routing";
import { serverApi } from "@/lib/api";

type Props = { params: Promise<{ locale: Locale; slug: string }> };

/** Asked for each visit: a paused institute is gone at once, and a new address is right at once. */
const read = cache(async (slug: string): Promise<Schemas["OpenInstitute"] | "missing" | "failed"> => {
  try {
    const api = serverApi({ fetch: (request) => fetch(request, { cache: "no-store" }) });
    const { data, response } = await api.GET("/api/v1/setu/open/{slug}/", { params: { path: { slug } } });
    return data ?? (response.status === 404 ? "missing" : "failed");
  } catch {
    return "failed";
  }
});

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, slug } = await params;
  const t = await getTranslations({ locale, namespace: "setu" });
  const institute = await read(slug);
  const robots = { index: false }; // search engines: slice 031
  if (typeof institute === "string") return { title: t("register.title"), robots };
  const about = institute.page?.about.replace(/\s+/g, " ").slice(0, 160);
  return { title: institute.name, description: about || `${t("register.title")}: ${institute.name}`, robots };
}

/** The public page of an institute and the link it sends (slice 025 US2, US5). */
export default async function Page({ params }: Props) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  return (
    <AuthMessages extra={["setu"]}>
      <div className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
        <RegisterPage slug={slug} institute={await read(slug)} />
      </div>
    </AuthMessages>
  );
}
