import { Check, ChevronRight, Play } from "lucide-react";
import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getFormatter, getTranslations, setRequestLocale } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { htmlToText, RichText } from "@/components/cms/RichText";
import { Picture } from "@/components/cms/Picture";
import { FormatBadge, LanguageBadge, LevelBadge } from "@/components/courses/Badges";
import { CourseCard } from "@/components/courses/CourseCard";
import { Curriculum } from "@/components/courses/Curriculum";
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
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { formatDuration } from "@/components/courses/format";
import { PathCard } from "@/components/courses/PathCard";
import { ResourceList } from "@/components/courses/ResourceList";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { type CourseDetail, getCourse, getCoursePaths, localeUrl, resolveRedirect } from "@/lib/courses";
import { pageMetadata, SITE_URL } from "@/lib/seo";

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
  });
}

function jsonLd(course: CourseDetail, locale: Locale): string {
  const url = `${SITE_URL}${locale === "hi" ? "/hi" : ""}${course.path}`;
  const data: Record<string, unknown>[] = [
    {
      "@context": "https://schema.org",
      "@type": "Course",
      name: course.title,
      description: course.short_description,
      url,
      inLanguage: course.content_language === "bilingual" ? ["en", "hi"] : course.content_language,
      isAccessibleForFree: true,
      provider: { "@type": "Organization", name: "Malay Online Classes", url: SITE_URL },
      offers: { "@type": "Offer", price: 0, priceCurrency: "INR", category: "Free" },
      hasCourseInstance: {
        "@type": "CourseInstance",
        courseMode: "online",
        courseWorkload: `PT${Math.max(1, course.total_minutes)}M`,
      },
    },
  ];
  if (course.faq.length) {
    data.push({
      "@context": "https://schema.org",
      "@type": "FAQPage",
      mainEntity: course.faq.map((item) => ({
        "@type": "Question",
        name: item.question,
        acceptedAnswer: { "@type": "Answer", text: htmlToText(item.answer_html) },
      })),
    });
  }
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={id} className="mt-12">
      <h2 id={id} className="mb-5 text-2xl font-bold text-text">
        {title}
      </h2>
      {children}
    </section>
  );
}

function BulletList({ items }: { items: string[] }) {
  return (
    <ul className="space-y-2">
      {items.map((item) => (
        <li key={item} className="flex gap-2 text-text">
          <ChevronRight aria-hidden="true" className="mt-1 size-4 shrink-0 text-muted" />
          {item}
        </li>
      ))}
    </ul>
  );
}

/** Course landing (spec US2-1): sections in order; empty sections are left out. */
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
  const tDuration = await getTranslations("duration");
  const labels = await progressLabels();
  const engagement = await engagementLabels();
  const tEngagement = await getTranslations("engagement");
  const readingOrder = course.chapters.flatMap((chapter) =>
    chapter.lessons.map(({ key, title, path }) => ({ key, title, path })),
  );
  const lessonKeys = readingOrder.map((item) => item.key);
  const format = await getFormatter();

  return (
    <>
      {course.fallback && <FallbackNotice />}
      <div lang={course.fallback ? course.content_locale : undefined}>
        <header className="border-b border-border bg-surface-2">
          <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-[1fr_minmax(0,26rem)] md:items-center md:py-14">
            <div>
              <nav aria-label={t("breadcrumb")} className="mb-4 text-sm text-muted">
                <Link href="/courses" className="underline-offset-4 hover:underline">
                  {t("breadcrumb")}
                </Link>
                <span aria-hidden="true"> / </span>
                <span>{course.subject.name}</span>
              </nav>
              <div className="mb-4 flex flex-wrap gap-2">
                <FormatBadge format={course.format} />
                <LevelBadge level={course.level} />
                <LanguageBadge language={course.content_language} />
              </div>
              <h1 className="text-3xl font-bold text-text md:text-5xl">{course.title}</h1>
              {course.subtitle && <p className="mt-3 text-lg text-muted md:text-xl">{course.subtitle}</p>}
              <p className="mt-4 flex flex-wrap gap-x-3 gap-y-1 text-sm text-muted">
                <span>{t("lessons", { count: course.lesson_count })}</span>
                <span aria-hidden="true">·</span>
                <span>{formatDuration(tDuration, course.total_minutes)}</span>
                {course.content_updated_at && (
                  <>
                    <span aria-hidden="true">·</span>
                    <span>
                      {t("updated", {
                        date: format.dateTime(new Date(course.content_updated_at), { dateStyle: "medium" }),
                      })}
                    </span>
                  </>
                )}
                {course.instructors.length > 0 && (
                  <>
                    <span aria-hidden="true">·</span>
                    <span>{t("by", { names: course.instructors.join(", ") })}</span>
                  </>
                )}
              </p>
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
            </div>
            {course.trailer ? (
              // trailer (004 FR-025): the cover is the play facade; the shell script swaps in the
              // embed page's player (no client code on this route for it)
              <a
                href={`${course.trailer.embed_url}?locale=${locale}`}
                data-enhance="video"
                data-video-src={`${course.trailer.embed_url}?locale=${locale}&autoplay=1`}
                data-video-title={t("watchTrailer")}
                className="group relative block overflow-hidden rounded-lg shadow-md"
              >
                {course.cover && (
                  <Picture
                    image={{ ...course.cover, alt: "" }}
                    sizes="(min-width: 768px) 26rem, 100vw"
                    priority
                    className="w-full object-cover"
                  />
                )}
                <span className="absolute inset-0 grid place-items-center bg-video/30">
                  <span className="inline-flex min-h-11 items-center gap-2 rounded-full bg-accent px-5 py-2 font-semibold text-on-accent shadow-lg transition-transform duration-[var(--duration-base)] group-hover:scale-105 motion-reduce:transition-none">
                    <Play aria-hidden="true" className="size-4 fill-current" />
                    {t("watchTrailer")}
                  </span>
                </span>
              </a>
            ) : (
              course.cover && (
                <Picture
                  image={course.cover}
                  sizes="(min-width: 768px) 26rem, 100vw"
                  priority
                  className="w-full rounded-lg object-cover shadow-md"
                />
              )
            )}
          </div>
        </header>

        <div className="mx-auto max-w-4xl px-4 pb-16 sm:px-6">
          {course.outcomes.length > 0 && (
            <Section id="outcomes" title={t("outcomes")}>
              <ul className="grid gap-3 sm:grid-cols-2">
                {course.outcomes.map((outcome) => (
                  <li key={outcome} className="flex gap-3 rounded-lg border border-border bg-surface p-4 text-text">
                    <Check aria-hidden="true" className="mt-0.5 size-5 shrink-0 text-success" />
                    {outcome}
                  </li>
                ))}
              </ul>
            </Section>
          )}

          <Section id="curriculum" title={t("curriculum")}>
            <p className="mb-4 text-sm text-muted">
              {t("chapters", { count: course.chapters.length })} · {t("lessons", { count: course.lesson_count })} ·{" "}
              {formatDuration(tDuration, course.total_minutes)}
            </p>
            <Curriculum chapters={course.chapters} />
          </Section>

          {course.about.length > 0 && (
            <Section id="about" title={t("about")}>
              <BlockStream blocks={course.about} locale={locale} nested />
            </Section>
          )}

          {(course.prerequisites.length > 0 || course.audience.length > 0) && (
            <div className="grid gap-x-10 md:grid-cols-2">
              {course.prerequisites.length > 0 && (
                <Section id="prerequisites" title={t("prerequisites")}>
                  <BulletList items={course.prerequisites} />
                </Section>
              )}
              {course.audience.length > 0 && (
                <Section id="audience" title={t("audience")}>
                  <BulletList items={course.audience} />
                </Section>
              )}
            </div>
          )}

          {course.instructors_full.length > 0 && (
            <Section id="instructors" title={t("instructors")}>
              <ul className="grid gap-4 sm:grid-cols-2">
                {course.instructors_full.map((person) => (
                  <li key={person.name} className="flex gap-4 rounded-lg border border-border bg-surface p-4">
                    {person.photo && (
                      <Picture
                        image={person.photo}
                        sizes="4rem"
                        className="size-16 shrink-0 rounded-full object-cover"
                      />
                    )}
                    <div>
                      <p className="font-semibold text-text">{person.name}</p>
                      {person.title && <p className="text-sm text-muted">{person.title}</p>}
                      {person.bio && <p className="mt-2 text-sm text-text">{person.bio}</p>}
                    </div>
                  </li>
                ))}
              </ul>
            </Section>
          )}

          {course.resources.length > 0 && (
            <Section id="resources" title={t("resources")}>
              <ResourceList items={course.resources} />
            </Section>
          )}

          {course.faq.length > 0 && (
            <Section id="faq" title={t("faq")}>
              <div className="space-y-3">
                {course.faq.map((item) => (
                  <details key={item.question} className="rounded-lg border border-border bg-surface text-text">
                    <summary className="min-h-11 cursor-pointer px-5 py-4 font-semibold">{item.question}</summary>
                    <div className="px-5 pb-5">
                      <RichText html={item.answer_html} className="text-muted" />
                    </div>
                  </details>
                ))}
              </div>
            </Section>
          )}
        </div>

        <div className="mx-auto max-w-6xl px-4 pb-12 sm:px-6">
          <DiscussionLoader
            kind="course"
            itemKey={course.key}
            labels={engagement}
            heading={tEngagement("commentsTab")}
          />
        </div>
        {(course.related.length > 0 || course.paths.length > 0) && (
          <div className="border-t border-border bg-surface-2">
            <div className="mx-auto max-w-6xl px-4 pb-16 sm:px-6">
              {course.paths.length > 0 && (
                <Section id="paths" title={t("paths")}>
                  <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    {course.paths.map((path) => (
                      <li key={path.slug}>
                        <PathCard path={path} />
                      </li>
                    ))}
                  </ul>
                </Section>
              )}
              {course.related.length > 0 && (
                <Section id="related" title={t("related")}>
                  <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                    {course.related.map((card) => (
                      <li key={card.slug}>
                        <CourseCard course={card} />
                      </li>
                    ))}
                  </ul>
                </Section>
              )}
            </div>
          </div>
        )}
      </div>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(course, locale) }} />
    </>
  );
}
