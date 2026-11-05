import { Route } from "lucide-react";
import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { Link } from "@/i18n/navigation";
import type { PathCard as Card } from "@/lib/courses";
import { formatDuration } from "./format";

/** A learning path card (catalog row, course landing, /paths). */
export function PathCard({ path }: { path: Card }) {
  const t = useTranslations("paths");
  const tLevel = useTranslations("course.level");
  const tDuration = useTranslations("duration");
  return (
    <article
      data-testid="path-card"
      className="relative flex h-full flex-col overflow-hidden rounded-lg border border-border bg-surface shadow-sm focus-within:ring-2 focus-within:ring-focus hover:shadow-md"
    >
      <div className="aspect-video bg-surface-2">
        {path.cover ? (
          <Picture
            image={{ ...path.cover, alt: "" }}
            sizes="(min-width: 1024px) 24rem, 90vw"
            className="size-full object-cover"
          />
        ) : (
          <div className="grid size-full place-items-center bg-primary text-on-primary">
            <Route aria-hidden="true" className="size-10" />
          </div>
        )}
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <p className="text-xs font-semibold tracking-wide text-muted uppercase">{t("eyebrow")}</p>
        <h3 className="text-lg font-semibold text-text">
          <Link prefetch={false} href={path.path} className="after:absolute after:inset-0 focus-visible:outline-none">
            {path.title}
          </Link>
        </h3>
        {path.description && <p className="line-clamp-2 text-sm text-muted">{path.description}</p>}
        <p className="mt-auto pt-2 text-sm text-muted">
          {t("summary", { count: path.course_count, duration: formatDuration(tDuration, path.total_minutes) })} ·{" "}
          {tLevel(path.level)}
        </p>
      </div>
    </article>
  );
}
