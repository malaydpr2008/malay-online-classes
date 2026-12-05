import type { Metadata } from "next";
import { setRequestLocale } from "next-intl/server";
import { BlogListView, blogListMetadata } from "@/components/blog/BlogListView";
import type { Locale } from "@/i18n/routing";

type Props = { params: Promise<{ locale: Locale }> };

// ISR (constitution IV): rendered on the first visit, refreshed on publish (tag `cms`) or every 5 min
export const revalidate = 300;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  return blogListMetadata({ locale, page: 1 });
}

/** /blog (018 US1): intro, featured article, categories, the latest 12 and numbered pages. */
export default async function BlogPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <BlogListView locale={locale} page={1} />;
}
