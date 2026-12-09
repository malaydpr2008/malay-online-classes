import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CompleteButton } from "@/components/progress/CompleteButton";
import { CourseProgressLine } from "@/components/progress/CourseProgressLine";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { JsonLd } from "@/components/seo/JsonLd";
import { LikeButton } from "@/components/engagement/LikeButton";
import { engagementLabels } from "@/components/engagement/server-labels";
import { LessonIsland } from "@/components/progress/LessonIsland";
import { ResumeNotice } from "@/components/progress/ResumeNotice";
import { SaveButton } from "@/components/progress/SaveButton";
import { ShareBar } from "@/components/sharing/ShareBar";
import { progressLabels } from "@/components/progress/server-labels";
import type { Locale } from "@/i18n/routing";
import { getCoursePaths, getLesson, localeUrl, resolveRedirect } from "@/lib/courses";
import { LessonView, lessonPath } from "@/components/courses/views/LessonView";
import * as ld from "@/lib/jsonld";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale; course: string; lesson: string }> };

export const revalidate = 300;
export const dynamicParams = true;

export async function generateStaticParams({ params }: { params: { course: string } }) {
  const entry = (await getCoursePaths()).find((item) => item.course === params.course);
  return (entry?.lessons ?? []).map((lesson) => ({ lesson }));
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

/** Lesson reader (FR-022, research R8): the markup is `LessonView`; this route adds its islands. */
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
  const tCourse = await getTranslations("course");
  const { lesson: body, next } = data;
  const video = body.video;
  const labels = await progressLabels();
  const engagement = await engagementLabels();
  const tEngagement = await getTranslations("engagement");
  const lessonKeys = data.curriculum.flatMap((chapter) => chapter.lessons.map((item) => item.key));

  return (
    <>
      <EditMark pageId={data.page_id} />
      <LessonView
        data={data}
        locale={locale}
        islands={{
          resume: <ResumeNotice lessonKey={body.key} duration={video?.duration_seconds ?? null} labels={labels} />,
          progressLine: (className) => (
            <CourseProgressLine lessonKeys={lessonKeys} labels={labels} className={className} />
          ),
          actions: (
            <>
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
            </>
          ),
          discussion: (
            <DiscussionLoader
              kind="lesson"
              itemKey={body.key}
              labels={engagement}
              heading={tEngagement("commentsTab")}
            />
          ),
          after: (
            <LessonIsland
              courseKey={data.course.key}
              lessonKey={body.key}
              kind={body.kind}
              duration={video?.duration_seconds ?? null}
              autoCompleteAt={body.auto_complete_at}
              nextPath={next?.path ?? null}
              labels={labels}
            />
          ),
        }}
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
