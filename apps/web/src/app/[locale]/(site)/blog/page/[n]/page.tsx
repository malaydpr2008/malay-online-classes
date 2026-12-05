import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { BlogListView, blogListMetadata } from "@/components/blog/BlogListView";
import type { Locale } from "@/i18n/routing";
import { BLOG_PATH, pageNumber } from "@/lib/blog";
import { localeUrl } from "@/lib/courses";

type Props = { params: Promise<{ locale: Locale; n: string }> };

export const revalidate = 300;
export const dynamicParams = true;

// builds without an API (002 R8): pages render on first request, then ISR
export function generateStaticParams() {
  return [];
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, n } = await params;
  const page = pageNumber(n);
  return page && page > 1 ? blogListMetadata({ locale, page }) : {};
}

/** /blog/page/N (018 US1): N ≥ 2; page 1 is /blog itself, anything else or past the end is 404. */
export default async function BlogListPage({ params }: Props) {
  const { locale, n } = await params;
  setRequestLocale(locale);
  const page = pageNumber(n);
  if (page === 1) permanentRedirect(localeUrl(BLOG_PATH, locale));
  if (!page) notFound();
  return <BlogListView locale={locale} page={page} />;
}
