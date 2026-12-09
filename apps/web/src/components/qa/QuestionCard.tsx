import { CirclePlay } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { ShownLanguageBadge } from "@/components/courses/Badges";
import { LikeCount } from "@/components/courses/LikeCount";
import { Link } from "@/i18n/navigation";
import type { QuestionCard as Card } from "@/lib/qa";
import { formatClock } from "@/lib/video/time";
import { cardClasses } from "@/components/ui/card";

const SIZES = "(min-width: 1024px) 22rem, (min-width: 640px) 45vw, 90vw";

/**
 * A video answer card (docs/02 § 7): the video's poster with its length, subject, title, date and
 * the public like count (only when the API sends one). The whole card is one link (the title).
 * Plain markup: used by the /answers list, related questions and CMS block 8 (server components).
 */
export function QuestionCard({
  question,
  priority = false,
  headingLevel = 3,
}: {
  question: Card;
  priority?: boolean;
  headingLevel?: 2 | 3;
}) {
  const t = useTranslations("qa");
  const locale = useLocale();
  const Heading = headingLevel === 2 ? "h2" : "h3";
  const date = new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(new Date(question.published_at));
  const length = question.duration_seconds ? formatClock(question.duration_seconds) : null;
  return (
    <article
      data-testid="question-card"
      lang={question.fallback ? question.content_locale : undefined}
      className={cardClasses({
        variant: "interactive",
        className: "group flex h-full flex-col overflow-hidden focus-within:ring-2 focus-within:ring-focus",
      })}
    >
      <div className="relative aspect-video overflow-hidden bg-surface-2">
        {question.thumbnail ? (
          <Picture
            image={{ ...question.thumbnail, alt: "" }}
            sizes={SIZES}
            priority={priority}
            className="size-full object-cover transition-transform duration-[var(--duration-slow)] ease-[var(--ease-standard)] group-hover:scale-[1.03]"
          />
        ) : (
          <div
            aria-hidden="true"
            className="block-brand block-gradient flex size-full items-center justify-center text-text"
          >
            <CirclePlay className="size-12 opacity-80" />
          </div>
        )}
        {question.fallback && (
          <ShownLanguageBadge language={question.content_locale} className="absolute end-3 top-3" />
        )}
        {length && (
          <span className="absolute end-2 bottom-2 rounded bg-video/85 px-1.5 py-0.5 font-mono text-xs text-on-video tabular-nums">
            <span className="sr-only">{t("videoLength", { duration: length })}</span>
            <span aria-hidden="true">{length}</span>
          </span>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-5">
        <p className="text-sm font-medium text-muted">{question.subject.name}</p>
        <Heading className="text-lg leading-snug font-semibold text-text">
          <Link
            href={question.path}
            prefetch={false}
            className="after:absolute after:inset-0 focus-visible:outline-none"
          >
            {question.title}
          </Link>
        </Heading>
        <p className="mt-auto flex flex-wrap gap-x-3 gap-y-1 border-t border-border pt-3 text-sm text-muted">
          <span>{t("published", { date })}</span>
          <LikeCount count={question.like_count} />
        </p>
      </div>
    </article>
  );
}
