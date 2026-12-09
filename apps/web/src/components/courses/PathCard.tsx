import { Route } from "lucide-react";
import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import type { PathCard as Card } from "@/lib/courses";
import { ShownLanguageBadge } from "./Badges";
import { formatDuration } from "./format";

/** A learning path card (catalog row, course landing, /paths); the language badge when it is shown in
 * the other language (slice 018d). */
export function PathCard({ path }: { path: Card }) {
  const t = useTranslations("paths");
  const tLevel = useTranslations("course.level");
  const tDuration = useTranslations("duration");
  return (
    <article
      data-testid="path-card"
      lang={path.fallback ? path.content_locale : undefined}
      className={cardClasses({
        variant: "interactive",
        className: "group flex h-full flex-col overflow-hidden focus-within:ring-2 focus-within:ring-focus",
      })}
    >
      <div className="relative aspect-video overflow-hidden bg-surface-2">
        {path.cover ? (
          <Picture
            image={{ ...path.cover, alt: "" }}
            sizes="(min-width: 1024px) 24rem, 90vw"
            className="size-full object-cover transition-transform duration-[var(--duration-slow)] ease-[var(--ease-standard)] group-hover:scale-[1.03]"
          />
        ) : (
          <div className="block-brand block-gradient grid size-full place-items-center text-text">
            <Route aria-hidden="true" className="size-10" />
          </div>
        )}
        {path.fallback && <ShownLanguageBadge language={path.content_locale} className="absolute end-3 top-3" />}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-5">
        <p className="text-sm font-medium text-muted">{t("eyebrow")}</p>
        <h3 className="text-lg font-semibold text-text">
          <Link prefetch={false} href={path.path} className="after:absolute after:inset-0 focus-visible:outline-none">
            {path.title}
          </Link>
        </h3>
        {path.description && <p className="line-clamp-2 text-sm text-muted">{path.description}</p>}
        <p className="mt-auto border-t border-border pt-3 text-sm text-muted">
          {t("summary", { count: path.course_count, duration: formatDuration(tDuration, path.total_minutes) })} ·{" "}
          {tLevel(path.level)}
        </p>
      </div>
    </article>
  );
}
