import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { cn } from "@/components/ui/cn";
import { EmptyState } from "@/components/ui/empty-state";
import { LearningArt } from "@/components/ui/illustrations";
import { Link } from "@/i18n/navigation";
import { type ArticleCard as Card, BLOG_PATH } from "@/lib/blog";
import { ArticleCard } from "./ArticleCard";

/**
 * A grid (or list) of article cards, or a designed empty state that leads back to the blog.
 * `priorityFirst` gives the first card's cover `priority` when it is the page's LCP image.
 */
export function ArticleList({
  articles,
  layout = "grid",
  headingLevel = 3,
  priorityFirst = false,
  emptyBack = true,
  className,
}: {
  articles: Card[];
  layout?: "grid" | "list";
  headingLevel?: 2 | 3;
  priorityFirst?: boolean;
  emptyBack?: boolean;
  className?: string;
}) {
  const t = useTranslations("blog");
  if (articles.length === 0) {
    return (
      <EmptyState
        className={className}
        level={headingLevel}
        art={<LearningArt />}
        title={t("empty.title")}
        body={t("empty.body")}
        action={
          emptyBack ? (
            <Link href={BLOG_PATH} className={buttonClasses({ variant: "primary" })}>
              {t("empty.back")}
            </Link>
          ) : undefined
        }
      />
    );
  }
  return (
    <ul
      className={cn(layout === "grid" ? "grid gap-6 sm:grid-cols-2 lg:grid-cols-3" : "flex flex-col gap-4", className)}
    >
      {articles.map((article, index) => (
        <li key={article.key}>
          <ArticleCard
            article={article}
            layout={layout}
            headingLevel={headingLevel}
            priority={priorityFirst && index === 0}
          />
        </li>
      ))}
    </ul>
  );
}
