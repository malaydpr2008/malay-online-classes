import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import type { CourseCard as Card } from "@/lib/courses";
import { FormatBadge, ShownLanguageBadge } from "./Badges";
import { formatDuration } from "./format";
import { LikeCount } from "./LikeCount";

const SIZES = {
  s: "(min-width: 1024px) 18rem, (min-width: 640px) 45vw, 80vw",
  m: "(min-width: 1024px) 24rem, (min-width: 640px) 45vw, 90vw",
  l: "(min-width: 1024px) 32rem, 90vw",
} as const;

/**
 * Course card (docs/02-course-structure.md § 4): cover, format badge, title, instructor, lessons and
 * duration, level. The whole card is one link (the title). The shell script adds a Learner's progress
 * ring (005 research R10). The like count appears only when the API sends one (006 FR-002). A course
 * shown in the other language carries its language badge (slice 018d).
 */
export function CourseCard({
  course,
  size = "m",
  priority = false,
  headingLevel = 3,
}: {
  course: Card;
  size?: keyof typeof SIZES;
  priority?: boolean;
  headingLevel?: 2 | 3;
}) {
  const t = useTranslations("course");
  const tDuration = useTranslations("duration");
  const Heading = headingLevel === 2 ? "h2" : "h3";
  return (
    <article
      data-ui="course-card"
      data-testid="course-card"
      data-course-key={course.key}
      data-progress-label={t("percentComplete", { percent: "{percent}" })}
      suppressHydrationWarning
      lang={course.fallback ? course.content_locale : undefined}
      className={cardClasses({
        variant: "interactive",
        className: "group flex h-full flex-col overflow-hidden focus-within:ring-2 focus-within:ring-focus",
      })}
    >
      <div className="relative aspect-video overflow-hidden bg-surface-2">
        {course.cover ? (
          <Picture
            image={{ ...course.cover, alt: "" }}
            sizes={SIZES[size]}
            priority={priority}
            className="size-full object-cover transition-transform duration-[var(--duration-slow)] ease-[var(--ease-standard)] group-hover:scale-[1.03]"
          />
        ) : (
          // no cover yet: a designed placeholder in the brand palette, same 16:9 box (no layout shift)
          <div aria-hidden="true" className="block-brand block-gradient grid size-full place-items-end p-4">
            <span className="line-clamp-2 text-lg leading-snug font-bold text-text">{course.subject.name}</span>
          </div>
        )}
        <FormatBadge format={course.format} className="absolute start-3 top-3" />
        {course.fallback && <ShownLanguageBadge language={course.content_locale} className="absolute end-3 top-3" />}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-5">
        <p className="text-sm font-medium text-muted">{course.subject.name}</p>
        <Heading className="text-lg leading-snug font-semibold text-text">
          {/* no prefetch: the course route's progress components would count on every page with cards */}
          <Link href={course.path} prefetch={false} className="after:absolute after:inset-0 focus-visible:outline-none">
            {course.title}
          </Link>
        </Heading>
        {course.instructors.length > 0 && (
          <p className="text-sm text-muted">{t("by", { names: course.instructors.join(", ") })}</p>
        )}
        <p className="mt-auto flex flex-wrap gap-x-3 gap-y-1 border-t border-border pt-3 text-sm text-muted">
          <span>{t("lessons", { count: course.lesson_count })}</span>
          <span aria-hidden="true">·</span>
          <span>{formatDuration(tDuration, course.total_minutes)}</span>
          <span aria-hidden="true">·</span>
          <span>{t(`level.${course.level}`)}</span>
          <LikeCount count={course.like_count} />
        </p>
      </div>
    </article>
  );
}
