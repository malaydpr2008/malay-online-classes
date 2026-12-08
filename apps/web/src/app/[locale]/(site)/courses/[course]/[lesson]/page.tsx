import { ChevronLeft, ChevronRight, ListTree } from "lucide-react";
import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { ReaderControls } from "@/components/courses/client/ReaderControls";
import { TocHighlighter } from "@/components/courses/client/TocHighlighter";
import { Curriculum } from "@/components/courses/Curriculum";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { formatDuration } from "@/components/courses/format";
import { AboutVideo } from "@/components/courses/AboutVideo";
import { ResourceList } from "@/components/courses/ResourceList";
import { LessonAnswers } from "@/components/qa/LessonAnswers";
import { CompleteButton } from "@/components/progress/CompleteButton";
import { CourseProgressLine } from "@/components/progress/CourseProgressLine";
import { SupportLine } from "@/components/donations/SupportLine";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { JsonLd } from "@/components/seo/JsonLd";
import { LikeButton } from "@/components/engagement/LikeButton";
import { engagementLabels } from "@/components/engagement/server-labels";
import { LessonIsland } from "@/components/progress/LessonIsland";
import { ResumeNotice } from "@/components/progress/ResumeNotice";
import { SaveButton } from "@/components/progress/SaveButton";
import { ShareBar } from "@/components/sharing/ShareBar";
import { progressLabels } from "@/components/progress/server-labels";
import { MarkerList } from "@/components/video/MarkerList";
import { videoLabels as loadVideoLabels } from "@/components/video/server-labels";
import { TranscriptPanel } from "@/components/video/TranscriptPanel";
import { VideoPoster } from "@/components/video/VideoPoster";
import { VideoStage } from "@/components/video/VideoStage";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { getCoursePaths, getLesson, type LessonDetail, localeUrl, resolveRedirect } from "@/lib/courses";
import * as ld from "@/lib/jsonld";
import { pageMetadata } from "@/lib/seo";
import { cardClasses } from "@/components/ui/card";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale; course: string; lesson: string }> };

export const revalidate = 300;
export const dynamicParams = true;

export async function generateStaticParams({ params }: { params: { course: string } }) {
  const entry = (await getCoursePaths()).find((item) => item.course === params.course);
  return (entry?.lessons ?? []).map((lesson) => ({ lesson }));
}

function lessonPath(data: LessonDetail): string {
  return `${data.course.path}/${data.lesson.slug}`;
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, course, lesson } = await params;
  const data = await getLesson(course, lesson, locale);
  if (!data) return {};
  return pageMetadata({
    locale,
    path: lessonPath(data),
    title: `${data.lesson.title} · ${data.course.title}`,
    description: data.seo.description,
    image: data.seo.image,
    type: data.lesson.kind === "video" ? "video.other" : "website",
    translations: data.translations,
    fallback: data.lesson.fallback,
    contentLocale: data.lesson.content_locale,
  });
}

/**
 * Lesson reader (FR-022, research R8): sticky TOC and curriculum on desktop, tabs on mobile,
 * CSS scroll progress bar, text size remembered on the device, Previous / Next across chapters.
 */
export default async function LessonReader({ params }: Props) {
  const { locale, course, lesson } = await params;
  setRequestLocale(locale);
  const data = await getLesson(course, lesson, locale);
  if (!data) {
    const target = await resolveRedirect(`/courses/${course}/${lesson}`, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  if (data.course.format === "masterclass") permanentRedirect(localeUrl(data.course.path, locale));
  const t = await getTranslations("lesson");
  const tCourse = await getTranslations("course");
  const tDuration = await getTranslations("duration");
  const { lesson: body, prev, next, toc } = { ...data, toc: data.lesson.toc };
  const hasResources = body.resources.length > 0;
  // video lessons (slice 004 US2): player, chapters, transcript
  const video = body.video;
  const videoLabels = video ? await loadVideoLabels() : null;
  const transcript = video?.transcript ?? null;
  const labels = await progressLabels();
  const engagement = await engagementLabels();
  const tEngagement = await getTranslations("engagement");
  const lessonKeys = data.curriculum.flatMap((chapter) => chapter.lessons.map((item) => item.key));
  const markers = video?.markers ?? [];
  const tabCount = 3 + (hasResources ? 1 : 0) + (transcript ? 1 : 0);

  const tocList = (
    <ol className="space-y-1 text-sm">
      {toc.map((entry) => (
        <li key={entry.id} className={entry.level === 3 ? "ps-4" : ""}>
          <a
            href={`#${entry.id}`}
            className="block rounded px-2 py-1.5 text-muted hover:text-text aria-[current]:bg-accent-soft aria-[current]:font-semibold aria-[current]:text-text"
          >
            {entry.text}
          </a>
        </li>
      ))}
    </ol>
  );

  return (
    <>
      <div className="reading-progress" aria-hidden="true" />
      <EditMark pageId={data.page_id} />
      {(body.fallback || data.course.fallback) && (
        <FallbackNotice language={body.fallback ? body.content_locale : data.course.content_locale} />
      )}
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-8 sm:px-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <div id="reader" lang={body.fallback ? body.content_locale : undefined}>
          <nav aria-label={tCourse("breadcrumb")} className="text-sm text-muted">
            <Link href="/courses" className="underline-offset-4 hover:underline">
              {tCourse("breadcrumb")}
            </Link>
            <span aria-hidden="true"> / </span>
            <Link href={data.course.path} className="underline-offset-4 hover:underline">
              {data.course.title}
            </Link>
          </nav>
          {video && videoLabels && (
            <div className="video-sticky -mx-4 mt-4 sm:mx-0">
              <VideoStage
                playable={video}
                labels={videoLabels}
                poster={<VideoPoster playable={video} priority />}
                className="sm:rounded-xl"
              />
            </div>
          )}
          <ResumeNotice lessonKey={body.key} duration={video?.duration_seconds ?? null} labels={labels} />
          <header className="mt-2 border-b border-border pb-6">
            <p className="text-sm font-semibold text-muted">
              {data.chapter.title} · {t("position", { position: data.position, total: data.total })}
            </p>
            <h1 className="mt-2 text-4xl font-extrabold tracking-heading text-text md:text-5xl">{body.title}</h1>
            <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
              <p className="text-sm text-muted">
                {t(video ? "watchTime" : "readingTime", {
                  duration: formatDuration(tDuration, body.duration_minutes),
                })}
              </p>
              <ReaderControls labels={{ group: t("textSize"), smaller: t("smaller"), larger: t("larger") }} />
            </div>
          </header>

          {toc.length > 1 && (
            <details className={cardClasses({ className: "mt-6 lg:hidden" })}>
              <summary className="flex min-h-11 cursor-pointer items-center gap-2 px-4 py-3 font-semibold text-text">
                <ListTree aria-hidden="true" className="size-4" />
                {t("contents")}
              </summary>
              <nav aria-label={t("contents")} className="px-2 pb-3">
                {tocList}
              </nav>
            </details>
          )}

          <div id="lesson-tabs" data-enhance="tabs" data-tab-count={tabCount} className="tabs-mobile-only mt-6">
            <div
              data-tablist=""
              hidden
              suppressHydrationWarning
              aria-label={t("tabs")}
              className="mb-6 flex gap-1 border-b border-border lg:hidden"
            >
              <button type="button" data-tab="lesson-notes" suppressHydrationWarning className="lesson-tab">
                {t("notes")}
              </button>
              {transcript && (
                <button type="button" data-tab="lesson-transcript" suppressHydrationWarning className="lesson-tab">
                  {t("transcript")}
                </button>
              )}
              {hasResources && (
                <button type="button" data-tab="lesson-resources" suppressHydrationWarning className="lesson-tab">
                  {t("resources")}
                </button>
              )}
              <button type="button" data-tab="lesson-contents" suppressHydrationWarning className="lesson-tab">
                {t("curriculum")}
              </button>
              <button type="button" data-tab="lesson-comments" suppressHydrationWarning className="lesson-tab">
                {tEngagement("commentsTab")}
              </button>
            </div>
            <section
              id="lesson-notes"
              data-tab-panel=""
              suppressHydrationWarning
              aria-label={t("notes")}
              className="reader-body"
            >
              {videoLabels && markers.length > 0 && (
                <div className="mb-6 lg:hidden">
                  <MarkerList markers={markers} heading={t("chapters")} />
                </div>
              )}
              <AboutVideo text={body.about_video} heading={t("aboutVideo")} />
              <BlockStream blocks={body.body} locale={locale} nested />
            </section>
            {transcript && videoLabels && (
              <section
                id="lesson-transcript"
                data-tab-panel=""
                suppressHydrationWarning
                aria-labelledby="lesson-transcript-title"
                className="mt-10"
              >
                <h2
                  id="lesson-transcript-title"
                  data-tab-title=""
                  suppressHydrationWarning
                  className="mb-4 text-xl font-bold text-text"
                >
                  {t("transcript")}
                </h2>
                <TranscriptPanel transcript={transcript} labels={videoLabels} lang={transcript.language} />
              </section>
            )}
            {hasResources && (
              <section
                id="lesson-resources"
                data-tab-panel=""
                suppressHydrationWarning
                aria-labelledby="lesson-resources-title"
                className="mt-10"
              >
                <h2 id="lesson-resources-title" className="mb-4 text-xl font-bold text-text">
                  {t("resources")}
                </h2>
                <ResourceList items={body.resources} />
              </section>
            )}
            <section
              id="lesson-contents"
              data-tab-panel=""
              suppressHydrationWarning
              aria-labelledby="lesson-contents-title"
              className="mt-10 lg:hidden"
            >
              <h2
                id="lesson-contents-title"
                data-tab-title=""
                suppressHydrationWarning
                className="mb-4 text-xl font-bold text-text"
              >
                {t("curriculum")}
              </h2>
              <CourseProgressLine lessonKeys={lessonKeys} labels={labels} className="mb-2" />
              <Curriculum chapters={data.curriculum} currentLesson={body.slug} compact />
            </section>
            {/* On phones the discussion is a tab; on desktop it follows the lesson's footer, below */}
            <section
              id="lesson-comments"
              data-tab-panel=""
              suppressHydrationWarning
              aria-label={tEngagement("commentsTab")}
              className="mt-10 lg:hidden"
            >
              <DiscussionLoader
                kind="lesson"
                itemKey={body.key}
                labels={engagement}
                heading={tEngagement("commentsTab")}
              />
            </section>
          </div>

          <div className="mt-12 flex flex-wrap items-start gap-3">
            <CompleteButton lessonKey={body.key} labels={labels} />
            <SaveButton kind="lesson" itemKey={body.key} labels={labels} />
            <LikeButton kind="lesson" itemKey={body.key} labels={engagement} />
            <ShareBar
              kind="lesson"
              itemKey={body.key}
              title={body.title}
              path={lessonPath(data)}
              locale={locale}
              startAt={body.kind === "video"}
            />
          </div>
          <nav aria-label={t("pagination")} className="mt-6 grid gap-3 border-t border-border pt-6 sm:grid-cols-2">
            {prev ? (
              <Link href={prev.path} rel="prev" className="lesson-nav">
                <ChevronLeft aria-hidden="true" className="size-5 shrink-0 rtl:rotate-180" />
                <span>
                  <span className="block text-xs text-muted">{t("previous")}</span>
                  <span className="block font-semibold" lang={prev.fallback ? prev.content_locale : undefined}>
                    {prev.title}
                  </span>
                </span>
              </Link>
            ) : (
              <span />
            )}
            {next ? (
              <Link href={next.path} rel="next" className="lesson-nav justify-end text-end">
                <span>
                  <span className="block text-xs text-muted">{t("next")}</span>
                  <span className="block font-semibold" lang={next.fallback ? next.content_locale : undefined}>
                    {next.title}
                  </span>
                </span>
                <ChevronRight aria-hidden="true" className="size-5 shrink-0 rtl:rotate-180" />
              </Link>
            ) : (
              <Link href={data.course.path} className="lesson-nav justify-end text-end">
                <span>
                  <span className="block text-xs text-muted">{t("endOfCourse")}</span>
                  <span className="block font-semibold">{t("backToCourse")}</span>
                </span>
                <ChevronRight aria-hidden="true" className="size-5 shrink-0 rtl:rotate-180" />
              </Link>
            )}
          </nav>
          {/* the end of a course: one quiet line, where Learners finish (016 research R7) */}
          {!next && <SupportLine />}
          <LessonAnswers items={body.related_questions} />
          <div className="mt-12 hidden lg:block">
            <DiscussionLoader
              kind="lesson"
              itemKey={body.key}
              labels={engagement}
              heading={tEngagement("commentsTab")}
            />
          </div>
        </div>

        <aside className="hidden lg:block">
          <div className="sticky top-20 max-h-[calc(100vh-6rem)] space-y-8 overflow-y-auto pb-8">
            {videoLabels && markers.length > 0 && <MarkerList markers={markers} heading={t("chapters")} />}
            {toc.length > 1 && (
              <nav id="toc" aria-label={t("contents")}>
                <h2 className="mb-2 px-2 text-sm font-semibold text-text">{t("contents")}</h2>
                {tocList}
              </nav>
            )}
            <div>
              <h2 className="mb-2 px-2 text-sm font-semibold text-text">{t("curriculum")}</h2>
              <CourseProgressLine lessonKeys={lessonKeys} labels={labels} className="mb-2 px-2" />
              <Curriculum chapters={data.curriculum} currentLesson={body.slug} compact />
            </div>
          </div>
        </aside>
      </div>
      {toc.length > 1 && <TocHighlighter navId="toc" headingIds={toc.map((entry) => entry.id)} />}
      <LessonIsland
        courseKey={data.course.key}
        lessonKey={body.key}
        kind={body.kind}
        duration={video?.duration_seconds ?? null}
        autoCompleteAt={body.auto_complete_at}
        nextPath={next?.path ?? null}
        labels={labels}
      />
      <JsonLd
        data={[
          ld.breadcrumbs(
            [
              { name: tCourse("breadcrumb"), path: "/courses" },
              { name: data.course.title, path: data.course.path },
              { name: body.title, path: lessonPath(data) },
            ],
            locale,
          ),
          body.kind === "video"
            ? ld.video(
                video,
                {
                  name: body.title,
                  description: data.seo.description,
                  uploadDate: body.published_at,
                  path: lessonPath(data),
                },
                locale,
              )
            : null,
        ]}
      />
    </>
  );
}
