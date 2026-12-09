import { useLocale, useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { LikeCount } from "@/components/courses/LikeCount";
import { Badge } from "@/components/ui/badge";
import { cardClasses } from "@/components/ui/card";
import { cn } from "@/components/ui/cn";
import { Link } from "@/i18n/navigation";
import type { ArticleCard as Card } from "@/lib/blog";
import { formatDate } from "./format";

const SIZES = {
  grid: "(min-width: 1024px) 24rem, (min-width: 640px) 45vw, 90vw",
  list: "(min-width: 640px) 16rem, 90vw",
  featured: "(min-width: 1024px) 40rem, 90vw",
} as const;

export type ArticleCardLayout = keyof typeof SIZES;

/**
 * Article card (specs/018-blog/contracts/web.md): 16:9 cover, category, title (the one link),
 * dek, authors, date (IST), reading time, and a language badge when the article is shown in its
 * other language (ADR-0016). Server markup only; one card everywhere articles are listed.
 */
export function ArticleCard({
  article,
  layout = "grid",
  priority = false,
  headingLevel = 3,
}: {
  article: Card;
  layout?: ArticleCardLayout;
  priority?: boolean;
  headingLevel?: 2 | 3;
}) {
  const t = useTranslations("blog");
  const tCms = useTranslations("cms");
  const locale = useLocale();
  const Heading = headingLevel === 2 ? "h2" : "h3";
  const lang = article.fallback ? article.shown_language : undefined;
  const horizontal = layout !== "grid";
  return (
    <article
      data-ui="article-card"
      data-testid="article-card"
      data-article-key={article.key}
      className={cardClasses({
        variant: "interactive",
        className: cn(
          "group flex h-full overflow-hidden focus-within:ring-2 focus-within:ring-focus",
          horizontal ? "flex-col sm:flex-row" : "flex-col",
        ),
      })}
    >
      <div
        className={cn(
          "relative aspect-video shrink-0 overflow-hidden bg-surface-2",
          layout === "list" && "sm:w-64",
          layout === "featured" && "sm:w-1/2 lg:w-3/5",
        )}
      >
        {article.cover ? (
          <Picture
            image={{ ...article.cover, alt: "" }}
            sizes={SIZES[layout]}
            priority={priority}
            className="size-full object-cover transition-transform duration-[var(--duration-slow)] ease-[var(--ease-standard)] group-hover:scale-[1.03]"
          />
        ) : (
          <div aria-hidden="true" className="block-brand block-gradient size-full" />
        )}
        {article.fallback && (
          <Badge variant="neutral" lang={article.shown_language} className="absolute start-3 top-3">
            {tCms(`languageBadge.${article.shown_language}`)}
          </Badge>
        )}
      </div>
      <div className={cn("flex flex-1 flex-col gap-2", layout === "featured" ? "p-6 lg:p-8" : "p-5")}>
        {article.category && <p className="text-sm font-medium text-muted">{article.category.name}</p>}
        <Heading
          lang={lang}
          className={cn(
            "leading-snug font-semibold text-text",
            layout === "featured" ? "text-2xl font-bold md:text-3xl" : "text-lg",
          )}
        >
          {/* no prefetch: article routes would be prefetched on every page with cards */}
          <Link
            href={article.path}
            prefetch={false}
            className="after:absolute after:inset-0 focus-visible:outline-none"
          >
            {article.title}
          </Link>
        </Heading>
        {article.dek && (
          <p lang={lang} className={cn("text-muted", layout === "featured" ? "line-clamp-3" : "line-clamp-2 text-sm")}>
            {article.dek}
          </p>
        )}
        <p className="mt-auto flex flex-wrap gap-x-3 gap-y-1 border-t border-border pt-3 text-sm text-muted">
          {article.authors.length > 0 && (
            <>
              <span>{article.authors.map((author) => author.name).join(", ")}</span>
              <span aria-hidden="true">·</span>
            </>
          )}
          <time dateTime={article.published_at}>{formatDate(article.published_at, locale)}</time>
          <span aria-hidden="true">·</span>
          <span>{t("readingTime", { minutes: article.reading_minutes })}</span>
          <LikeCount count={article.like_count} />
        </p>
      </div>
    </article>
  );
}
