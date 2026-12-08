import { ListTree } from "lucide-react";
import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { ArticleCard } from "@/components/blog/ArticleCard";
import { ArticleHeader } from "@/components/blog/ArticleHeader";
import { AuthorBox } from "@/components/blog/AuthorBox";
import { ReadingProgress } from "@/components/blog/ReadingProgress";
import { Picture } from "@/components/cms/Picture";
import { ReaderControls } from "@/components/courses/client/ReaderControls";
import { TocHighlighter } from "@/components/courses/client/TocHighlighter";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { LikeButton } from "@/components/engagement/LikeButton";
import { engagementLabels } from "@/components/engagement/server-labels";
import { JsonLd } from "@/components/seo/JsonLd";
import { ShareBar } from "@/components/sharing/ShareBar";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { BLOG_PATH, getArticle } from "@/lib/blog";
import { resolveRedirect } from "@/lib/courses";
import * as ld from "@/lib/jsonld";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = { params: Promise<{ locale: Locale; article: string }> };

export const revalidate = 300;
export const dynamicParams = true;

// builds without an API (002 R8): articles render on first request, then ISR
export function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, article } = await params;
  const data = await getArticle(article, locale);
  if (!data) return {};
  return pageMetadata({
    locale,
    path: data.path,
    title: data.seo.title,
    description: data.seo.description,
    image: data.seo.image,
    translations: data.translations,
    fallback: data.fallback,
    contentLocale: data.shown_language,
    noindex: data.seo.noindex,
  });
}

/**
 * An article (018 US1, contracts/web.md § Article page): header, cover (the LCP image), the
 * language notice of a one-language article, contents (a `<details>` on phones, a sticky aside on
 * large screens), body, tags, author boxes and related articles.
 */
export default async function ArticlePage({ params }: Props) {
  const { locale, article: slug } = await params;
  setRequestLocale(locale);
  const data = await getArticle(slug, locale);
  if (!data) {
    const target = await resolveRedirect(`${BLOG_PATH}/${slug}`, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  const t = await getTranslations("blog");
  const engagement = await engagementLabels();
  const lang = data.fallback ? data.shown_language : undefined;
  const toc = data.toc;
  const tocList = (
    <ol className="space-y-1 text-sm">
      {toc.map((entry) => (
        <li key={entry.id} className={entry.level === 3 ? "ps-4" : ""}>
          <a
            href={`#${entry.id}`}
            className="block rounded px-2 py-1.5 text-muted hover:text-text aria-[current]:bg-accent-soft aria-[current]:font-semibold aria-[current]:text-text"
          >
            {entry.text}
          </a>
        </li>
      ))}
    </ol>
  );

  return (
    <>
      <ReadingProgress />
      <EditMark pageId={data.page_id} />
      {data.fallback && <FallbackNotice language={data.shown_language} article />}
      <article className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <nav aria-label={t("breadcrumb")} className="mb-4 text-sm text-muted">
          <Link href={BLOG_PATH} className="underline-offset-4 hover:underline">
            {t("title")}
          </Link>
        </nav>
        <div className="max-w-3xl">
          <ArticleHeader
            article={data}
            controls={<ReaderControls labels={{ group: t("textSize"), smaller: t("smaller"), larger: t("larger") }} />}
          />
        </div>
        {data.cover && (
          <figure className="mt-8 aspect-video overflow-hidden rounded-xl bg-surface-2">
            <Picture
              image={data.cover}
              sizes="(min-width: 1152px) 72rem, 100vw"
              priority
              className="size-full object-cover"
            />
          </figure>
        )}

        <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_16rem]">
          <div className="min-w-0">
            {toc.length > 1 && (
              <details className={cardClasses({ className: "mb-8 lg:hidden" })}>
                <summary className="flex min-h-11 cursor-pointer items-center gap-2 px-4 py-3 font-semibold text-text">
                  <ListTree aria-hidden="true" className="size-4" />
                  {t("toc")}
                </summary>
                <nav aria-label={t("toc")} className="px-2 pb-3">
                  {tocList}
                </nav>
              </details>
            )}
            <div lang={lang} className="reader-body space-y-6">
              <BlockStream blocks={data.body} locale={locale} nested />
            </div>

            {data.tags.length > 0 && (
              <ul className="mt-10 flex flex-wrap gap-2" aria-label={t("tags")}>
                {data.tags.map((tag) => (
                  <li key={tag.slug}>
                    <Link
                      href={`${BLOG_PATH}/tag/${tag.slug}`}
                      prefetch={false}
                      className="inline-flex min-h-11 items-center rounded-full border border-border px-3 text-sm text-muted hover:text-text"
                    >
                      #{tag.name}
                    </Link>
                  </li>
                ))}
              </ul>
            )}

            <div className="mt-8 flex flex-wrap items-start gap-3">
              <LikeButton kind="article" itemKey={data.key} labels={engagement} />
              {/* the shared link opens the version shown here (`/hi/blog/…` for a Hindi-only article) */}
              <ShareBar
                kind="article"
                itemKey={data.key}
                title={data.title}
                path={`${BLOG_PATH}/${data.slug}`}
                locale={data.shown_language as Locale}
              />
            </div>

            <div className="mt-10 space-y-4">
              {data.authors.map((author) => (
                <AuthorBox key={author.slug} author={author} />
              ))}
            </div>

            {data.allow_comments && (
              <div className="mt-12">
                <DiscussionLoader kind="article" itemKey={data.key} labels={engagement} heading={t("discussion")} />
              </div>
            )}
          </div>
          {toc.length > 1 && (
            <aside className="hidden lg:block">
              <nav id="toc" aria-label={t("toc")} className="sticky top-20 max-h-[calc(100vh-6rem)] overflow-y-auto">
                <h2 className="mb-2 px-2 text-sm font-semibold text-text">{t("toc")}</h2>
                {tocList}
              </nav>
            </aside>
          )}
        </div>

        {data.related.length > 0 && (
          <section aria-labelledby="article-related" className="mt-16">
            <h2 id="article-related" className="mb-4 text-2xl font-bold text-text">
              {t("related")}
            </h2>
            <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {data.related.map((card) => (
                <li key={card.key}>
                  <ArticleCard article={card} />
                </li>
              ))}
            </ul>
          </section>
        )}
      </article>
      {toc.length > 1 && <TocHighlighter navId="toc" headingIds={toc.map((entry) => entry.id)} />}
      <JsonLd
        data={[
          ld.blogPosting(
            {
              title: data.title,
              path: data.path,
              published_at: data.published_at,
              shown_language: data.shown_language,
              dek: data.dek,
              updated_at: data.updated_at,
              image: data.seo.image ?? data.cover,
              authors: data.authors,
            },
            data.shown_language,
          ),
          ld.breadcrumbs(
            [
              { name: t("title"), path: BLOG_PATH },
              { name: data.title, path: data.path },
            ],
            locale,
          ),
        ]}
      />
    </>
  );
}
