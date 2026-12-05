import { useTranslations } from "next-intl";
import { ArticleList as Cards } from "@/components/blog/ArticleList";
import { Link } from "@/i18n/navigation";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";
import { buttonClasses } from "@/components/ui/button";

/**
 * #37 Article list (slice 018) — the latest articles, a category, a tag or chosen articles. Cards come
 * resolved from the API (public articles only, in the page's language); no cards → nothing, so the
 * home row stays hidden while the blog is a draft.
 */
export function ArticleList({ value }: BlockProps<"article_list">) {
  const t = useTranslations("blocks.articles");
  if (!value.cards.length) return null;
  return (
    <div aria-label={value.heading || t("label")} role="region">
      {(value.heading || value.more_href) && (
        <SectionHeading
          className="mb-6"
          title={value.heading}
          action={
            value.more_href && (
              <Link href={value.more_href} prefetch={false} className={buttonClasses({ variant: "link" })}>
                {t("more")}
              </Link>
            )
          }
        />
      )}
      <Cards articles={value.cards} layout={value.layout} emptyBack={false} />
    </div>
  );
}
