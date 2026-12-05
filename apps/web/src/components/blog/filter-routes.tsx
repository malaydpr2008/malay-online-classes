import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { BLOG_PATH, pageNumber } from "@/lib/blog";
import { localeUrl } from "@/lib/courses";
import { BlogListView, blogListMetadata, type FilterKind } from "./BlogListView";

type Props = { params: Promise<{ locale: Locale; slug: string; n?: string }> };

const SLUG = /^[a-z0-9-]{1,80}$/;

/** `/blog/{kind}/{slug}` and `/blog/{kind}/{slug}/page/N` (018 US4): the list view with one filter. */
export function filterRoute(kind: FilterKind) {
  async function view(props: Props) {
    const { locale, slug, n } = await props.params;
    const page = n === undefined ? 1 : pageNumber(n);
    return { locale, slug, n, page, valid: SLUG.test(slug) && page !== null };
  }

  async function metadata(props: Props): Promise<Metadata> {
    const { locale, slug, page, valid } = await view(props);
    return valid && page ? blogListMetadata({ locale, page, kind, slug }) : {};
  }

  async function Page(props: Props) {
    const { locale, slug, n, page, valid } = await view(props);
    setRequestLocale(locale);
    if (n !== undefined && page === 1) permanentRedirect(localeUrl(`${BLOG_PATH}/${kind}/${slug}`, locale));
    if (!valid || !page) notFound();
    return <BlogListView locale={locale} page={page} kind={kind} slug={slug} />;
  }

  return { metadata, Page };
}
