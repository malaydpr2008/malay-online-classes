import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import * as ld from "@/lib/jsonld";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CompleteButton } from "@/components/progress/CompleteButton";
import { LessonIsland } from "@/components/progress/LessonIsland";
import { ResumeNotice } from "@/components/progress/ResumeNotice";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { LikeButton } from "@/components/engagement/LikeButton";
import { engagementLabels } from "@/components/engagement/server-labels";
import { SaveButton } from "@/components/progress/SaveButton";
import { ShareBar } from "@/components/sharing/ShareBar";
import { progressLabels } from "@/components/progress/server-labels";
import type { Locale } from "@/i18n/routing";
import { getMasterclass, resolveRedirect } from "@/lib/courses";
import { MasterclassView } from "@/components/courses/views/MasterclassView";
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
  const tCourse = await getTranslations("course");
  const progress = await progressLabels();
  const engagement = await engagementLabels();
  const tEngagement = await getTranslations("engagement");

  return (
    <>
      <EditMark pageId={course.page_id} />
      <MasterclassView
        data={data}
        locale={locale}
        islands={{
          actions: (
            <>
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
            </>
          ),
          discussion: (
            <DiscussionLoader
              kind="course"
              itemKey={course.key}
              labels={engagement}
              heading={tEngagement("commentsTab")}
            />
          ),
          after: (
            <LessonIsland
              courseKey={course.key}
              lessonKey={lesson.key}
              kind={lesson.kind}
              duration={video.duration_seconds ?? null}
              autoCompleteAt={lesson.auto_complete_at}
              nextPath={null}
              labels={progress}
            />
          ),
        }}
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
