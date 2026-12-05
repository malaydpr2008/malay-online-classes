import { useLocale, useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { Picture } from "@/components/cms/Picture";
import { Link } from "@/i18n/navigation";
import type { ArticleDetail } from "@/lib/blog";
import { formatDate } from "./format";

/**
 * An article's header (contracts/web.md): category, title, dek, authors (photo + name, each a link
 * to their list), published and updated dates (IST) and reading time; `controls` sits in the last row.
 */
export function ArticleHeader({ article, controls }: { article: ArticleDetail; controls?: ReactNode }) {
  const t = useTranslations("blog");
  const locale = useLocale();
  return (
    <header>
      {article.category && (
        <Link
          href={`/blog/category/${article.category.slug}`}
          prefetch={false}
          className="text-sm font-semibold tracking-wide text-muted uppercase underline-offset-4 hover:text-text hover:underline"
        >
          {article.category.name}
        </Link>
      )}
      <h1
        lang={article.fallback ? article.shown_language : undefined}
        className="mt-2 text-4xl font-extrabold tracking-heading text-text md:text-5xl"
      >
        {article.title}
      </h1>
      {article.dek && (
        <p lang={article.fallback ? article.shown_language : undefined} className="mt-4 text-xl text-muted">
          {article.dek}
        </p>
      )}
      <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3">
        {article.authors.length > 0 && (
          <ul className="flex flex-wrap items-center gap-3">
            {article.authors.map((author) => (
              <li key={author.slug}>
                <Link
                  href={`/blog/author/${author.slug}`}
                  prefetch={false}
                  className="flex min-h-11 items-center gap-2 font-semibold text-text underline-offset-4 hover:underline"
                >
                  {author.photo && (
                    <Picture
                      image={{ ...author.photo, alt: "" }}
                      sizes="2.5rem"
                      className="size-10 rounded-full object-cover"
                    />
                  )}
                  {author.name}
                </Link>
              </li>
            ))}
          </ul>
        )}
        <p className="flex flex-wrap gap-x-3 gap-y-1 text-sm text-muted">
          <time dateTime={article.published_at}>
            {t("published", { date: formatDate(article.published_at, locale, "long") })}
          </time>
          {article.updated_at && (
            <>
              <span aria-hidden="true">·</span>
              <time dateTime={article.updated_at}>
                {t("updated", { date: formatDate(article.updated_at, locale, "long") })}
              </time>
            </>
          )}
          <span aria-hidden="true">·</span>
          <span>{t("readingTime", { minutes: article.reading_minutes })}</span>
        </p>
      </div>
      {controls && <div className="mt-4 flex justify-end">{controls}</div>}
    </header>
  );
}
