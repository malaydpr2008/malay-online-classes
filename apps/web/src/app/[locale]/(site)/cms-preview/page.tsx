import { CircleAlert, Clock } from "lucide-react";
import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { ArticleView } from "@/components/blog/views/ArticleView";
import { CmsPageView } from "@/components/cms/CmsPageView";
import { CatalogView } from "@/components/courses/views/CatalogView";
import { CourseView } from "@/components/courses/views/CourseView";
import { LessonView } from "@/components/courses/views/LessonView";
import { MasterclassView } from "@/components/courses/views/MasterclassView";
import { AnswersView } from "@/components/qa/views/AnswersView";
import { QuestionView } from "@/components/qa/views/QuestionView";
import type { Locale } from "@/i18n/routing";
import { getPreview, type PreviewPayload } from "@/lib/cms";

type Props = {
  params: Promise<{ locale: Locale }>;
  searchParams: Promise<{ content_type?: string; token?: string }>;
};

// Drafts from the content admin's preview (research R6): rendered per request, never cached or indexed.
export const dynamic = "force-dynamic";
export const metadata: Metadata = { robots: { index: false, follow: false } };

/** Every page type in its own layout, without likes, discussion, progress or sharing (slice 018d US3). */
function Draft({ payload, locale }: { payload: PreviewPayload; locale: Locale }) {
  switch (payload.kind) {
    case "page":
      return <CmsPageView page={payload.page} locale={locale} preview />;
    case "courses_index":
      return <CatalogView catalog={payload.catalog} rows={null} locale={locale} />;
    case "course":
      return <CourseView course={payload.course} locale={locale} />;
    case "masterclass":
      return <MasterclassView data={payload.masterclass} locale={locale} preview />;
    case "lesson":
      return <LessonView data={payload.lesson} locale={locale} preview />;
    case "answers_index":
      return <AnswersView data={payload.answers} query={{}} locale={locale} />;
    case "question":
      return <QuestionView data={payload.question} locale={locale} preview />;
    case "article":
      return <ArticleView data={payload.article} locale={locale} />;
  }
}

export default async function PreviewPage({ params, searchParams }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const { content_type: contentType, token } = await searchParams;
  const result =
    contentType && token ? await getPreview(contentType, token) : ({ ok: false, reason: "expired" } as const);
  const t = await getTranslations("cms.preview");

  if (!result.ok) {
    const expired = result.reason === "expired";
    const Icon = expired ? Clock : CircleAlert;
    return (
      <section
        data-testid={expired ? "preview-expired" : "preview-unavailable"}
        className="mx-auto max-w-2xl px-4 py-20 text-center sm:px-6"
      >
        <Icon aria-hidden="true" className="mx-auto size-10 text-muted" />
        <h1 className="mt-4 text-3xl font-bold text-text">{t(expired ? "expiredTitle" : "unavailableTitle")}</h1>
        <p className="mt-3 text-lg text-muted">{t(expired ? "expiredBody" : "unavailableBody")}</p>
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
      <Draft payload={result.payload} locale={locale} />
    </>
  );
}
