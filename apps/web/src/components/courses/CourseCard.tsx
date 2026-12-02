import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { Link } from "@/i18n/navigation";
import type { CourseCard as Card } from "@/lib/courses";
import { FormatBadge } from "./Badges";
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
 * ring (005 research R10). The like count appears only when the API sends one (006 FR-002).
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
      lang={course.fallback ? "en" : undefined}
      className="group relative flex h-full flex-col overflow-hidden rounded-lg border border-border bg-surface shadow-sm transition-shadow duration-[var(--duration-base)] focus-within:ring-2 focus-within:ring-focus hover:shadow-md"
    >
      <div className="relative aspect-video overflow-hidden bg-surface-2">
        {course.cover && (
          <Picture
            image={{ ...course.cover, alt: "" }}
            sizes={SIZES[size]}
            priority={priority}
            className="size-full object-cover"
          />
        )}
        <FormatBadge format={course.format} className="absolute start-3 top-3" />
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <p className="text-xs font-semibold tracking-wide text-muted uppercase">{course.subject.name}</p>
        <Heading className="text-lg leading-snug font-semibold text-text">
          {/* no prefetch: the course route's progress components would count on every page with cards */}
          <Link href={course.path} prefetch={false} className="after:absolute after:inset-0 focus-visible:outline-none">
            {course.title}
          </Link>
        </Heading>
        {course.instructors.length > 0 && (
          <p className="text-sm text-muted">{t("by", { names: course.instructors.join(", ") })}</p>
        )}
        <p className="mt-auto flex flex-wrap gap-x-3 gap-y-1 pt-2 text-sm text-muted">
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
