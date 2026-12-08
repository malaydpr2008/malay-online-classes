import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import * as ld from "@/lib/jsonld";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { Picture } from "@/components/cms/Picture";
import { FormatBadge, LanguageBadge, LevelBadge } from "@/components/courses/Badges";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { formatDuration } from "@/components/courses/format";
import { ResourceList } from "@/components/courses/ResourceList";
import { MarkerList } from "@/components/video/MarkerList";
import { videoLabels as loadVideoLabels } from "@/components/video/server-labels";
import { TranscriptPanel } from "@/components/video/TranscriptPanel";
import { VideoPoster } from "@/components/video/VideoPoster";
import { CompleteButton } from "@/components/progress/CompleteButton";
import { LessonIsland } from "@/components/progress/LessonIsland";
import { ResumeNotice } from "@/components/progress/ResumeNotice";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { LikeButton } from "@/components/engagement/LikeButton";
import { engagementLabels } from "@/components/engagement/server-labels";
import { SaveButton } from "@/components/progress/SaveButton";
import { SupportCard } from "@/components/donations/SupportCard";
import { ShareBar } from "@/components/sharing/ShareBar";
import { progressLabels } from "@/components/progress/server-labels";
import { VideoStage } from "@/components/video/VideoStage";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { getMasterclass, resolveRedirect } from "@/lib/courses";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale; course: string }> };

export const revalidate = 300;
export const dynamicParams = true;

// builds without an API (002 R8): masterclasses render on first request, then ISR
export function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, course } = await params;
  const data = await getMasterclass(course, locale);
  if (!data) return {};
  return pageMetadata({
    locale,
    path: data.course.path,
    title: data.course.title,
    description: data.course.short_description,
    image: data.course.seo.image,
    type: "video.other",
    translations: data.course.translations,
    fallback: data.course.fallback,
    contentLocale: data.course.content_locale,
  });
}

/**
 * Masterclass (004 US4, FR-023): a cinematic page with the hero player, a chapters rail from the
 * markers, the notes article, transcript, resources and instructors.
 */
export default async function MasterclassPage({ params }: Props) {
  const { locale, course: slug } = await params;
  setRequestLocale(locale);
  const data = await getMasterclass(slug, locale);
  if (!data) {
    const target = await resolveRedirect(`/masterclass/${slug}`, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  const { course, lesson } = data;
  const video = lesson.video;
  if (!video) notFound();
  const t = await getTranslations("masterclass");
  const tCourse = await getTranslations("course");
  const tDuration = await getTranslations("duration");
  const labels = await loadVideoLabels();
  const progress = await progressLabels();
  const engagement = await engagementLabels();
  const tEngagement = await getTranslations("engagement");

  return (
    <>
      <EditMark pageId={course.page_id} />
      {course.fallback && <FallbackNotice language={course.content_locale} />}
      <div lang={course.fallback ? course.content_locale : undefined}>
        <section aria-labelledby="masterclass-title" className="bg-video text-on-video">
          <div className="mx-auto grid max-w-7xl gap-6 px-0 py-0 sm:px-6 sm:py-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
            <div className="video-sticky">
              <VideoStage
                playable={video}
                labels={labels}
                poster={<VideoPoster playable={video} priority />}
                className="sm:rounded-xl"
              />
            </div>
            <div className="px-4 pb-6 sm:px-0 lg:max-h-[min(70vh,42rem)] lg:overflow-y-auto">
              <nav aria-label={tCourse("breadcrumb")} className="mb-3 text-sm text-video-muted">
                <Link href="/courses" className="underline-offset-4 hover:underline">
                  {tCourse("breadcrumb")}
                </Link>
              </nav>
              <h1 id="masterclass-title" className="text-2xl font-bold tracking-heading md:text-3xl">
                {course.title}
              </h1>
              {course.subtitle && <p className="mt-2 text-video-muted">{course.subtitle}</p>}
              <p className="mt-3 text-sm text-video-muted">
                {formatDuration(tDuration, lesson.duration_minutes)}
                {course.instructors.length > 0 && <> · {tCourse("by", { names: course.instructors.join(", ") })}</>}
              </p>
              <ResumeNotice lessonKey={lesson.key} duration={video.duration_seconds ?? null} labels={progress} />
              <div className="mt-2 flex flex-wrap items-start gap-3">
                <CompleteButton lessonKey={lesson.key} labels={progress} tone="video" />
                <SaveButton kind="course" itemKey={course.key} labels={progress} tone="video" />
                <LikeButton kind="course" itemKey={course.key} labels={engagement} tone="video" />
                <ShareBar
                  kind="course"
                  itemKey={course.key}
                  title={course.title}
                  path={course.path}
                  locale={locale}
                  startAt
                  tone="video"
                />
              </div>
              {video.markers.length > 0 && (
                <div className="masterclass-rail mt-6">
                  <MarkerList markers={video.markers} heading={t("chapters")} variant="rail" />
                </div>
              )}
            </div>
          </div>
        </section>

        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
          <div className="space-y-12">
            <div className="flex flex-wrap gap-2">
              <FormatBadge format={course.format} />
              <LevelBadge level={course.level} />
              <LanguageBadge language={course.content_language} />
            </div>
            {lesson.body.length > 0 && (
              <section aria-labelledby="masterclass-notes" className="reader-body">
                <h2 id="masterclass-notes" className="mb-4 text-2xl font-bold tracking-heading text-text">
                  {t("notes")}
                </h2>
                <BlockStream blocks={lesson.body} locale={locale} nested />
              </section>
            )}
            {video.transcript && (
              <section aria-labelledby="masterclass-transcript">
                <h2 id="masterclass-transcript" className="mb-4 text-2xl font-bold tracking-heading text-text">
                  {t("transcript")}
                </h2>
                <TranscriptPanel transcript={video.transcript} labels={labels} lang={video.transcript.language} />
              </section>
            )}
            <SupportCard />
            <DiscussionLoader
              kind="course"
              itemKey={course.key}
              labels={engagement}
              heading={tEngagement("commentsTab")}
            />
          </div>
          <aside className="space-y-10">
            {lesson.resources.length > 0 && (
              <section aria-labelledby="masterclass-resources">
                <h2 id="masterclass-resources" className="mb-4 text-lg font-bold text-text">
                  {tCourse("resources")}
                </h2>
                <ResourceList items={lesson.resources} />
              </section>
            )}
            {course.instructors_full.length > 0 && (
              <section aria-labelledby="masterclass-instructors">
                <h2 id="masterclass-instructors" className="mb-4 text-lg font-bold text-text">
                  {tCourse("instructors")}
                </h2>
                <ul className="space-y-4">
                  {course.instructors_full.map((person) => (
                    <li key={person.name} className="flex gap-3">
                      {person.photo && (
                        <Picture
                          image={person.photo}
                          sizes="3.5rem"
                          className="size-14 shrink-0 rounded-full object-cover"
                        />
                      )}
                      <div>
                        <p className="font-semibold text-text">{person.name}</p>
                        {person.title && <p className="text-sm text-muted">{person.title}</p>}
                      </div>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </aside>
        </div>
      </div>
      <LessonIsland
        courseKey={course.key}
        lessonKey={lesson.key}
        kind={lesson.kind}
        duration={video.duration_seconds ?? null}
        autoCompleteAt={lesson.auto_complete_at}
        nextPath={null}
        labels={progress}
      />
      <JsonLd
        data={[
          ld.video(
            video,
            {
              name: course.title,
              description: course.short_description,
              uploadDate: lesson.published_at,
              path: course.path,
            },
            locale,
          ),
          ld.breadcrumbs(
            [
              { name: tCourse("breadcrumb"), path: "/courses" },
              { name: course.title, path: course.path },
            ],
            locale,
          ),
        ]}
      />
    </>
  );
}
