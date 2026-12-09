import type { ReactNode } from "react";
import { getTranslations } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { CourseCard } from "@/components/courses/CourseCard";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { QuestionCard } from "@/components/qa/QuestionCard";
import { videoLabels as loadVideoLabels } from "@/components/video/server-labels";
import { VideoPoster } from "@/components/video/VideoPoster";
import { VideoStage } from "@/components/video/VideoStage";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import type { QuestionDetail } from "@/lib/qa";

/** The route's islands (like, share; discussion). The admin preview passes none and shows the
 * video's poster only (slice 018d US3). */
export type QuestionIslands = { actions?: ReactNode; discussion?: ReactNode };

/**
 * A video answer (007 US1, US4): the player first (the question's title is the LCP text beside
 * it), then the question, the optional written answer, likes, discussion and related questions.
 */
export async function QuestionView({
  data,
  locale,
  islands,
  preview = false,
}: {
  data: QuestionDetail;
  locale: Locale;
  islands?: QuestionIslands;
  preview?: boolean;
}) {
  const t = await getTranslations("qa");
  const labels = await loadVideoLabels();
  const date = new Intl.DateTimeFormat(locale, { dateStyle: "long" }).format(new Date(data.published_at));
  const related = data.related_content;

  return (
    <>
      {data.fallback && <FallbackNotice language={data.content_locale} />}
      <div lang={data.fallback ? data.content_locale : undefined}>
        <section aria-labelledby="question-title" className="bg-video text-on-video">
          <div className="mx-auto grid max-w-7xl gap-6 px-0 py-0 sm:px-6 sm:py-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
            <div className="video-sticky">
              {preview ? (
                <VideoPoster playable={data.video} priority />
              ) : (
                <VideoStage
                  playable={data.video}
                  labels={labels}
                  poster={<VideoPoster playable={data.video} priority />}
                  className="sm:rounded-xl"
                />
              )}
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
              {islands?.actions && <div className="mt-4 flex flex-wrap items-start gap-3">{islands.actions}</div>}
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
            {islands?.discussion}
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
    </>
  );
}
