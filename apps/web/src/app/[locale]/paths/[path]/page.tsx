import { ChevronRight } from "lucide-react";
import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { LevelBadge } from "@/components/courses/Badges";
import { CourseCard } from "@/components/courses/CourseCard";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { formatDuration } from "@/components/courses/format";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { getLearningPath, getLearningPaths, resolveRedirect } from "@/lib/courses";
import { localeAlternates } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale; path: string }> };

export const revalidate = 300;
export const dynamicParams = true;

export async function generateStaticParams({ params }: { params: { locale: string } }) {
  return (await getLearningPaths(params.locale as Locale)).map((path) => ({ path: path.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, path: slug } = await params;
  const path = await getLearningPath(slug, locale);
  if (!path) return {};
  const image = path.seo.image;
  return {
    title: path.seo.title,
    description: path.seo.description || undefined,
    alternates: localeAlternates(path.path, locale),
    robots: path.fallback ? { index: false, follow: true } : undefined,
    openGraph: image ? { images: [{ url: image.src, width: image.width, height: image.height }] } : undefined,
  };
}

/** /paths/[path] (US4-1): a numbered stepper of courses with notes and a "Start the path" CTA. */
export default async function PathPage({ params }: Props) {
  const { locale, path: slug } = await params;
  setRequestLocale(locale);
  const path = await getLearningPath(slug, locale);
  if (!path) {
    const target = await resolveRedirect(`/paths/${slug}`, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  const t = await getTranslations("paths");
  const tDuration = await getTranslations("duration");
  const first = path.items[0];

  return (
    <>
      {path.fallback && <FallbackNotice />}
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6" lang={path.fallback ? "en" : undefined}>
        <nav aria-label={t("title")} className="mb-4 text-sm text-muted">
          <Link href="/paths" className="underline-offset-4 hover:underline">
            {t("title")}
          </Link>
        </nav>
        <header>
          <p className="text-sm font-semibold tracking-wide text-muted uppercase">{t("eyebrow")}</p>
          <h1 className="mt-2 text-3xl font-bold text-text md:text-5xl">{path.title}</h1>
          {path.description && <p className="mt-4 max-w-2xl text-lg text-muted">{path.description}</p>}
          <div className="mt-4 flex flex-wrap items-center gap-3 text-sm text-muted">
            <LevelBadge level={path.level} />
            <span>
              {t("summary", { count: path.course_count, duration: formatDuration(tDuration, path.total_minutes) })}
            </span>
          </div>
          {first && (
            <Link
              href={first.course.path}
              className="mt-6 inline-flex min-h-11 items-center gap-2 rounded-md bg-accent px-5 py-3 font-semibold text-on-accent shadow-sm hover:opacity-90"
            >
              {t("startPath")}
              <ChevronRight aria-hidden="true" className="size-4 rtl:rotate-180" />
            </Link>
          )}
        </header>

        <section aria-labelledby="path-steps" className="mt-12">
          <h2 id="path-steps" className="mb-6 text-2xl font-bold text-text">
            {t("steps")}
          </h2>
          <ol className="relative space-y-8 border-s-2 border-border ps-8">
            {path.items.map((step, index) => (
              <li key={step.course.slug} className="relative">
                <span
                  aria-hidden="true"
                  className="absolute -start-[2.85rem] top-0 grid size-9 place-items-center rounded-full bg-primary text-sm font-bold text-on-primary"
                >
                  {index + 1}
                </span>
                <p className="mb-2 text-sm font-semibold text-muted">
                  {t("step", { number: index + 1 })}
                  {step.note && <span className="font-normal"> · {step.note}</span>}
                </p>
                <div className="max-w-md">
                  <CourseCard course={step.course} />
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </>
  );
}
