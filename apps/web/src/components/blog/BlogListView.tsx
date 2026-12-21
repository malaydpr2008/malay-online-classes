import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getTranslations } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { Picture } from "@/components/cms/Picture";
import { JsonLd } from "@/components/seo/JsonLd";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import {
  type ArticleList as List,
  BLOG_PATH,
  type Blog,
  type BlogFilter,
  getArticles,
  getBlog,
  listPath,
} from "@/lib/blog";
import * as ld from "@/lib/jsonld";
import { pageMetadata } from "@/lib/seo";
import { ArticleCard } from "./ArticleCard";
import { ArticleList } from "./ArticleList";
import { latestList } from "./latest";
import { Pager } from "./Pager";
import { EditMark } from "@/components/shell/EditMark";

export type FilterKind = keyof BlogFilter;
export type ListView = { locale: Locale; page: number; kind?: FilterKind; slug?: string };

const CHIP =
  "inline-flex min-h-11 items-center gap-2 rounded-full border border-border px-4 text-sm text-text hover:bg-surface-2";

function basePath({ kind, slug }: ListView): string {
  return kind && slug ? `${BLOG_PATH}/${kind}/${slug}` : BLOG_PATH;
}

async function load(view: ListView): Promise<{ blog: Blog; list: List }> {
  const filter: BlogFilter = view.kind && view.slug ? { [view.kind]: view.slug } : {};
  const [blog, list] = await Promise.all([getBlog(view.locale), getArticles(view.locale, view.page, filter)]);
  if (!blog || !list) notFound();
  return { blog, list };
}

async function titleOf(view: ListView, blog: Blog, list: List): Promise<string> {
  const t = await getTranslations({ locale: view.locale, namespace: "blog" });
  const base = list.filter && view.kind ? t(`${view.kind}.title`, { name: list.filter.name }) : blog.title;
  return view.page > 1 ? t("pager.pageTitle", { title: base, n: view.page }) : base;
}

/** Head metadata of a blog list (`/blog`, its pages and the category, tag and author lists). */
export async function blogListMetadata(view: ListView): Promise<Metadata> {
  const filter: BlogFilter = view.kind && view.slug ? { [view.kind]: view.slug } : {};
  const [blog, list] = await Promise.all([getBlog(view.locale), getArticles(view.locale, view.page, filter)]);
  if (!blog || !list) return {};
  const metadata = await pageMetadata({
    locale: view.locale,
    path: listPath(basePath(view), view.page),
    title: await titleOf(view, blog, list),
    description: list.filter?.seo.description || blog.seo.description,
    image: blog.seo.image,
    translations: blog.translations,
    noindex: blog.seo.noindex,
  });
  // the language's feed, for feed readers (018 US4)
  return { ...metadata, alternates: { ...metadata.alternates, types: { "application/rss+xml": blog.feed_url } } };
}

/**
 * A blog list page (contracts/web.md): page 1 of `/blog` has the intro, the featured article and
 * the category and tag chips; every list has its cards (12 a page) and numbered pages.
 */
export async function BlogListView(view: ListView) {
  const { locale, page } = view;
  const { blog, list } = await load(view);
  const t = await getTranslations("blog");
  const title = await titleOf(view, blog, list);
  const home = !list.filter && page === 1;
  const featured = home ? blog.featured : null;
  const latest = latestList({ home, featured, results: list.results });
  const author = list.filter?.author;
  const base = basePath(view);
  const crumbs = [{ name: blog.title, path: BLOG_PATH }];
  if (base !== BLOG_PATH || page > 1) crumbs.push({ name: title, path: listPath(base, page) });

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      {/* only /blog itself is the blog page; filtered and later pages are lists (018b) */}
      {home && <EditMark pageId={blog.page_id} />}
      <header className="mb-8 max-w-3xl">
        {!home && (
          <nav aria-label={t("breadcrumb")} className="mb-3 text-sm text-muted">
            <Link href={BLOG_PATH} className="underline-offset-4 hover:underline">
              {blog.title}
            </Link>
          </nav>
        )}
        {author ? (
          <div className="flex items-center gap-4">
            {author.photo && (
              <Picture
                image={{ ...author.photo, alt: "" }}
                sizes="5rem"
                className="size-20 shrink-0 rounded-full object-cover"
              />
            )}
            <div>
              <h1 className="text-3xl font-bold text-text md:text-4xl">{title}</h1>
              {author.bio && <p className="mt-2 text-muted">{author.bio}</p>}
            </div>
          </div>
        ) : (
          <h1 className="text-3xl font-bold text-text md:text-4xl">{title}</h1>
        )}
        {list.filter?.description && <p className="mt-3 text-lg text-muted">{list.filter.description}</p>}
        {home &&
          (blog.intro.length > 0 ? (
            <div className="mt-3 text-lg text-muted">
              <BlockStream blocks={blog.intro} locale={locale} nested />
            </div>
          ) : (
            <p className="mt-3 text-lg text-muted">{t("intro")}</p>
          ))}
      </header>

      {featured && (
        <section aria-labelledby="blog-featured" className="mb-10">
          <h2 id="blog-featured" className="sr-only">
            {t("featured")}
          </h2>
          <ArticleCard article={featured} layout="featured" priority />
        </section>
      )}

      {home && blog.categories.length > 0 && (
        <nav aria-labelledby="blog-categories" className="mb-8">
          <h2 id="blog-categories" className="mb-3 text-sm font-semibold tracking-wide text-muted uppercase">
            {t("categories")}
          </h2>
          <ul className="flex flex-wrap gap-2">
            {blog.categories.map((category) => (
              <li key={category.slug}>
                <Link href={`${BLOG_PATH}/category/${category.slug}`} prefetch={false} className={CHIP}>
                  {category.name}
                  {/* the count with its word, for screen readers too: "Religion, 1 article" (026b FR-010) */}
                  <span aria-hidden="true" className="text-muted">
                    {category.count}
                  </span>
                  <span className="sr-only">, {t("chipCount", { count: category.count })}</span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      )}

      {latest.show && (
        <section aria-labelledby="blog-list">
          <h2 id="blog-list" className={home ? "mb-4 text-2xl font-bold text-text" : "sr-only"}>
            {home ? t("latest") : title}
          </h2>
          <ArticleList articles={latest.cards} priorityFirst={!featured} emptyBack={latest.emptyBack} />
          <Pager base={base} page={page} pages={list.pages} />
        </section>
      )}

      {home && blog.tags.length > 0 && (
        <nav aria-labelledby="blog-tags" className="mt-12">
          <h2 id="blog-tags" className="mb-3 text-sm font-semibold tracking-wide text-muted uppercase">
            {t("tags")}
          </h2>
          <ul className="flex flex-wrap gap-2">
            {blog.tags.map((tag) => (
              <li key={tag.slug}>
                <Link href={`${BLOG_PATH}/tag/${tag.slug}`} prefetch={false} className={CHIP}>
                  #{tag.name}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      )}

      <JsonLd
        data={[
          ld.blog({ name: title, path: listPath(base, page), posts: list.results }, locale),
          ld.breadcrumbs(crumbs, locale),
        ]}
      />
    </div>
  );
}
