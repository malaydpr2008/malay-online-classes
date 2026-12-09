import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import * as ld from "@/lib/jsonld";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { LikeButton } from "@/components/engagement/LikeButton";
import { ShareBar } from "@/components/sharing/ShareBar";
import { engagementLabels } from "@/components/engagement/server-labels";
import type { Locale } from "@/i18n/routing";
import { resolveRedirect } from "@/lib/courses";
import { getQuestion } from "@/lib/qa";
import { QuestionView } from "@/components/qa/views/QuestionView";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale; question: string }> };

export const revalidate = 300;
export const dynamicParams = true;

// builds without an API (002 R8): Questions render on first request, then ISR
export function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, question } = await params;
  const data = await getQuestion(question, locale);
  if (!data) return {};
  return pageMetadata({
    locale,
    path: data.path,
    title: data.seo.title,
    description: data.seo.description,
    image: data.seo.image,
    type: "video.other",
    translations: data.translations,
    fallback: data.fallback,
    contentLocale: data.content_locale,
  });
}

/**
 * A video answer (007 US1, US4): the player first (the question's title is the LCP text beside
 * it), then the question, the optional written answer, likes, discussion and related questions.
 */
export default async function QuestionPage({ params }: Props) {
  const { locale, question: slug } = await params;
  setRequestLocale(locale);
  const data = await getQuestion(slug, locale);
  if (!data) {
    const target = await resolveRedirect(`/answers/${slug}`, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  const t = await getTranslations("qa");
  const tEngagement = await getTranslations("engagement");
  const engagement = await engagementLabels();

  return (
    <>
      <EditMark pageId={data.page_id} />
      <QuestionView
        data={data}
        locale={locale}
        islands={{
          actions: (
            <>
              <LikeButton kind="question" itemKey={data.key} labels={engagement} tone="video" />
              <ShareBar
                kind="question"
                itemKey={data.key}
                title={data.title}
                path={data.path}
                locale={locale}
                startAt
                tone="video"
              />
            </>
          ),
          discussion: (
            <DiscussionLoader
              kind="question"
              itemKey={data.key}
              labels={engagement}
              heading={tEngagement("commentsTab")}
            />
          ),
        }}
      />
      <JsonLd
        data={[
          ld.video(
            data.video,
            { name: data.title, description: data.question, uploadDate: data.published_at, path: data.path },
            locale,
          ),
          ld.breadcrumbs(
            [
              { name: t("title"), path: "/answers" },
              { name: data.title, path: data.path },
            ],
            locale,
          ),
        ]}
      />
    </>
  );
}
