import { ChevronRight } from "lucide-react";
import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { htmlToText } from "@/components/cms/RichText";
import { CourseView } from "@/components/courses/views/CourseView";
import { JsonLd } from "@/components/seo/JsonLd";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { LikeButton } from "@/components/engagement/LikeButton";
import { engagementLabels } from "@/components/engagement/server-labels";
import { CourseProgressLayer } from "@/components/progress/CourseProgressLayer";
import { CourseProgressLine } from "@/components/progress/CourseProgressLine";
import { ResumeCta } from "@/components/progress/ResumeCta";
import { SaveButton } from "@/components/progress/SaveButton";
import { ShareBar } from "@/components/sharing/ShareBar";
import { progressLabels } from "@/components/progress/server-labels";
import { SignInNote } from "@/components/progress/SignInNote";
import type { Locale } from "@/i18n/routing";
import { getCourse, getCoursePaths, localeUrl, resolveRedirect } from "@/lib/courses";
import * as ld from "@/lib/jsonld";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale; course: string }> };

// ISR (contracts/web-routes.md): static + on-demand revalidation (tag "cms"), 5-minute safety net.
export const revalidate = 300;
export const dynamicParams = true;

export async function generateStaticParams() {
  return (await getCoursePaths()).map((entry) => ({ course: entry.course }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, course: slug } = await params;
  const course = await getCourse(slug, locale);
  if (!course) return {};
  return pageMetadata({
    locale,
    path: course.path,
    title: course.seo.title,
    description: course.seo.description,
    image: course.seo.image,
    translations: course.translations,
    fallback: course.fallback,
    contentLocale: course.content_locale,
  });
}

/** Course landing (spec US2-1): the markup is `CourseView`; this route adds its islands. */
export default async function CourseLanding({ params }: Props) {
  const { locale, course: slug } = await params;
  setRequestLocale(locale);
  const course = await getCourse(slug, locale);
  if (!course) {
    const target = await resolveRedirect(`/courses/${slug}`, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  if (course.format === "masterclass") permanentRedirect(localeUrl(course.path, locale));
  const t = await getTranslations("course");
  const labels = await progressLabels();
  const engagement = await engagementLabels();
  const tEngagement = await getTranslations("engagement");
  const readingOrder = course.chapters.flatMap((chapter) =>
    chapter.lessons.map(({ key, title, path }) => ({ key, title, path })),
  );
  const lessonKeys = readingOrder.map((item) => item.key);

  return (
    <>
      <EditMark pageId={course.page_id} />
      <CourseView
        course={course}
        locale={locale}
        islands={{
          actions: (
            <>
              {course.first_lesson && (
                <ResumeCta href={course.first_lesson.path} labels={labels}>
                  {t("startLearning")}
                  <ChevronRight aria-hidden="true" className="size-4 rtl:rotate-180" />
                </ResumeCta>
              )}
              <div className="mt-3 flex flex-wrap items-start gap-3">
                <SaveButton kind="course" itemKey={course.key} labels={labels} />
                <LikeButton kind="course" itemKey={course.key} labels={engagement} />
                <ShareBar kind="course" itemKey={course.key} title={course.title} path={course.path} locale={locale} />
              </div>
              <CourseProgressLine lessonKeys={lessonKeys} labels={labels} className="mt-3" />
              <CourseProgressLayer courseKey={course.key} readingOrder={readingOrder} />
              <SignInNote labels={labels} />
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
        }}
      />
      <JsonLd
        data={[
          ld.course(course, locale),
          ld.faq(course.faq.map((item) => ({ question: item.question, answer: htmlToText(item.answer_html) }))),
          ld.breadcrumbs(
            [
              { name: t("breadcrumb"), path: "/courses" },
              { name: course.title, path: course.path },
            ],
            locale,
          ),
        ]}
      />
    </>
  );
}
