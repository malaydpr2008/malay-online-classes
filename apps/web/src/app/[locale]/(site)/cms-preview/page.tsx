import { Clock } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CmsPageView } from "@/components/cms/CmsPageView";
import type { Locale } from "@/i18n/routing";
import { getPreview } from "@/lib/cms";

type Props = {
  params: Promise<{ locale: Locale }>;
  searchParams: Promise<{ content_type?: string; token?: string }>;
};

// Drafts from the content admin's preview (research R6): rendered per request, never cached or indexed.
export const dynamic = "force-dynamic";
export const metadata: Metadata = { robots: { index: false, follow: false } };

export default async function PreviewPage({ params, searchParams }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const { content_type: contentType, token } = await searchParams;
  const page = contentType && token ? await getPreview(contentType, token) : null;
  const t = await getTranslations("cms.preview");

  if (!page) {
    return (
      <section data-testid="preview-expired" className="mx-auto max-w-2xl px-4 py-20 text-center sm:px-6">
        <Clock aria-hidden="true" className="mx-auto size-10 text-muted" />
        <h1 className="mt-4 text-3xl font-bold text-text">{t("expiredTitle")}</h1>
        <p className="mt-3 text-lg text-muted">{t("expiredBody")}</p>
      </section>
    );
  }

  return (
    <>
      <p
        role="status"
        data-testid="preview-banner"
        className="border-b border-warning/40 bg-warning/10 px-4 py-2 text-center text-sm font-medium text-text"
      >
        {t("banner")}
      </p>
      <CmsPageView page={page} locale={locale} preview />
    </>
  );
}
