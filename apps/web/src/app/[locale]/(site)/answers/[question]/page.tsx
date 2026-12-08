import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import * as ld from "@/lib/jsonld";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { CourseCard } from "@/components/courses/CourseCard";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { LikeButton } from "@/components/engagement/LikeButton";
import { ShareBar } from "@/components/sharing/ShareBar";
import { engagementLabels } from "@/components/engagement/server-labels";
import { QuestionCard } from "@/components/qa/QuestionCard";
import { videoLabels as loadVideoLabels } from "@/components/video/server-labels";
import { VideoPoster } from "@/components/video/VideoPoster";
import { VideoStage } from "@/components/video/VideoStage";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { resolveRedirect } from "@/lib/courses";
import { getQuestion } from "@/lib/qa";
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
  const labels = await loadVideoLabels();
  const engagement = await engagementLabels();
  const date = new Intl.DateTimeFormat(locale, { dateStyle: "long" }).format(new Date(data.published_at));
  const related = data.related_content;

  return (
    <>
      <EditMark pageId={data.page_id} />
      {data.fallback && <FallbackNotice language={data.content_locale} />}
      <div lang={data.fallback ? data.content_locale : undefined}>
        <section aria-labelledby="question-title" className="bg-video text-on-video">
          <div className="mx-auto grid max-w-7xl gap-6 px-0 py-0 sm:px-6 sm:py-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
            <div className="video-sticky">
              <VideoStage
                playable={data.video}
                labels={labels}
                poster={<VideoPoster playable={data.video} priority />}
                className="sm:rounded-xl"
              />
            </div>
            <div className="px-4 pb-6 sm:px-0">
              <nav aria-label={t("breadcrumb")} className="mb-3 text-sm text-video-muted">
                <Link href="/answers" className="underline-offset-4 hover:underline">
                  {t("breadcrumb")}
                </Link>
                <span aria-hidden="true"> · </span>
                <span>{data.subject.name}</span>
              </nav>
              <h1 id="question-title" className="text-2xl font-bold md:text-3xl">
                {data.title}
              </h1>
              <p className="mt-3 text-sm text-video-muted">
                {t("published", { date })}
                {data.asked_by && <> · {t("askedBy", { name: data.asked_by })}</>}
              </p>
              <div className="mt-4 flex flex-wrap items-start gap-3">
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
              </div>
            </div>
          </div>
        </section>

        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
          <div className="space-y-12">
            <section aria-labelledby="question-text">
              <h2 id="question-text" className="mb-3 text-sm font-semibold tracking-wide text-muted uppercase">
                {t("theQuestion")}
              </h2>
              <p className="text-lg whitespace-pre-line text-text">{data.question}</p>
              {data.tags.length > 0 && (
                <ul className="mt-4 flex flex-wrap gap-2" aria-label={t("tagFilter")}>
                  {data.tags.map((tag) => (
                    <li key={tag.slug}>
                      <Link
                        href={`/answers?tag=${encodeURIComponent(tag.slug)}`}
                        prefetch={false}
                        className="inline-flex min-h-11 items-center rounded-full border border-border px-3 text-sm text-muted hover:text-text"
                      >
                        {tag.name}
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </section>
            {data.answer.length > 0 && (
              <section aria-labelledby="question-answer" className="reader-body">
                <h2 id="question-answer" className="mb-4 text-2xl font-bold text-text">
                  {t("writtenAnswer")}
                </h2>
                <BlockStream blocks={data.answer} locale={locale} nested />
              </section>
            )}
            <DiscussionLoader
              kind="question"
              itemKey={data.key}
              labels={engagement}
              heading={tEngagement("commentsTab")}
            />
          </div>
          <aside className="space-y-10">
            {related && (
              <section aria-labelledby="question-learn-more">
                <h2 id="question-learn-more" className="mb-4 text-lg font-bold text-text">
                  {t("relatedContent")}
                </h2>
                {related.lesson && (
                  <p className="mb-3">
                    <Link
                      href={related.lesson.path}
                      prefetch={false}
                      className="font-semibold text-text underline underline-offset-4"
                    >
                      {related.lesson.title}
                    </Link>
                  </p>
                )}
                <CourseCard course={related.course} size="s" />
              </section>
            )}
            <section className="rounded-lg bg-surface-2 p-5">
              <p className="text-sm text-text">{t("askIntro")}</p>
              <Link
                href="/answers/ask"
                prefetch={false}
                className="mt-3 inline-flex min-h-11 items-center font-semibold text-text underline underline-offset-4"
              >
                {t("ask")}
              </Link>
            </section>
          </aside>
        </div>

        {data.related.length > 0 && (
          <section aria-labelledby="question-related" className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
            <h2 id="question-related" className="mb-4 text-2xl font-bold text-text">
              {t("related")}
            </h2>
            <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {data.related.map((question) => (
                <li key={question.slug}>
                  <QuestionCard question={question} />
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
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
