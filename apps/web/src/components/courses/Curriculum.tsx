import { Check, ChevronDown, Download, FileText, PlayCircle } from "lucide-react";
import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import type { Chapter, LessonRef } from "@/lib/courses";
import { formatDuration } from "./format";
import { cardClasses } from "@/components/ui/card";
import { ShownLanguageBadge } from "./Badges";

const KIND_ICON = { article: FileText, resource: Download, video: PlayCircle } as const;

function LessonRow({ lesson, current }: { lesson: LessonRef; current: boolean }) {
  const t = useTranslations("course.kind");
  const tLesson = useTranslations("lesson");
  const tDuration = useTranslations("duration");
  const Icon = KIND_ICON[lesson.kind];
  return (
    <li data-lesson-key={lesson.key} suppressHydrationWarning>
      <Link
        href={lesson.path}
        aria-current={current ? "page" : undefined}
        className={`flex min-h-11 items-center gap-3 rounded-md px-3 py-2 text-sm hover:bg-surface-2 ${
          current ? "bg-accent-soft font-semibold text-text" : "text-text"
        }`}
      >
        <Icon aria-hidden="true" className="size-4 shrink-0 text-muted" />
        <span className="sr-only">{t(lesson.kind)}: </span>
        <span className="flex-1" lang={lesson.fallback ? lesson.content_locale : undefined}>
          {lesson.title}
        </span>
        {lesson.fallback && <ShownLanguageBadge language={lesson.content_locale} />}
        {current && <span className="sr-only">({tLesson("current")})</span>}
        {/* fixed slot: the tick appears without moving anything (005 research R10) */}
        <span data-tick="" className="size-4 shrink-0 text-success">
          <Check aria-hidden="true" className="size-4" />
          <span className="sr-only">{tLesson("completed")}</span>
        </span>
        <span className="shrink-0 text-xs text-muted">{formatDuration(tDuration, lesson.duration_minutes)}</span>
      </Link>
    </li>
  );
}

/**
 * Chapters → lessons as native disclosures (no JS). The first chapter (or the current lesson's) is open.
 * A lesson in the other language only (a mixed course, slice 018d) sits in its place with its badge.
 * Used on the course landing page and in the reader's sidebar.
 */
export function Curriculum({
  chapters,
  currentLesson,
  compact = false,
}: {
  chapters: Chapter[];
  currentLesson?: string;
  compact?: boolean;
}) {
  const t = useTranslations("course");
  const openIndex = currentLesson
    ? Math.max(
        0,
        chapters.findIndex((chapter) => chapter.lessons.some((lesson) => lesson.slug === currentLesson)),
      )
    : 0;
  return (
    <div className={compact ? "space-y-2" : "space-y-3"}>
      {chapters.map((chapter, index) => (
        <details
          key={chapter.slug}
          id={compact ? undefined : chapter.slug}
          open={index === openIndex}
          className={cardClasses({ className: "group" })}
        >
          <summary className="flex min-h-11 cursor-pointer list-none items-center gap-3 px-4 py-3 [&::-webkit-details-marker]:hidden">
            <span className="flex-1">
              <span
                lang={chapter.fallback ? chapter.content_locale : undefined}
                className={`block font-semibold text-text ${compact ? "text-sm" : ""}`}
              >
                {chapter.title}
              </span>
              {!compact && (
                <span className="block text-sm text-muted">{t("lessons", { count: chapter.lessons.length })}</span>
              )}
            </span>
            <ChevronDown
              aria-hidden="true"
              className="size-5 shrink-0 text-muted transition-transform duration-[var(--duration-base)] group-open:rotate-180"
            />
          </summary>
          {!compact && chapter.summary && <p className="px-4 pb-2 text-sm text-muted">{chapter.summary}</p>}
          <ol className="space-y-1 px-2 pb-3">
            {chapter.lessons.map((lesson) => (
              <LessonRow key={lesson.slug} lesson={lesson} current={lesson.slug === currentLesson} />
            ))}
          </ol>
        </details>
      ))}
    </div>
  );
}
