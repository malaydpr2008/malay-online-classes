import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { DiscussionLoader } from "@/components/engagement/DiscussionLoader";
import { LikeButton } from "@/components/engagement/LikeButton";
import { engagementLabels } from "@/components/engagement/server-labels";
import { JsonLd } from "@/components/seo/JsonLd";
import { ShareBar } from "@/components/sharing/ShareBar";
import type { Locale } from "@/i18n/routing";
import { BLOG_PATH, getArticle } from "@/lib/blog";
import { ArticleView } from "@/components/blog/views/ArticleView";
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
  return (
    <>
      <EditMark pageId={data.page_id} />
      <ArticleView
        data={data}
        locale={locale}
        islands={{
          actions: (
            <>
              <LikeButton kind="article" itemKey={data.key} labels={engagement} />
              {/* the shared link opens the version shown here (`/hi/blog/…` for a Hindi-only article) */}
              <ShareBar
                kind="article"
                itemKey={data.key}
                title={data.title}
                path={`${BLOG_PATH}/${data.slug}`}
                locale={data.shown_language as Locale}
              />
            </>
          ),
          discussion: (
            <DiscussionLoader kind="article" itemKey={data.key} labels={engagement} heading={t("discussion")} />
          ),
        }}
      />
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
