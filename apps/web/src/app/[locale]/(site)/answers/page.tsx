import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { getQuestions, questionParams } from "@/lib/qa";
import { AnswersView } from "@/components/qa/views/AnswersView";
import { getSiteChrome } from "@/lib/cms";
import { pageMetadata } from "@/lib/seo";
import { EditMark } from "@/components/shell/EditMark";

type Props = {
  params: Promise<{ locale: Locale }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "qa" });
  const chrome = await getSiteChrome(locale);
  return pageMetadata({
    locale,
    path: "/answers",
    title: t("title"),
    description: t("intro"),
    image: chrome?.cards.answers,
    // filtered and searched views are shareable, not separate pages for search engines
    noindex: Object.keys(questionParams(await searchParams)).length > 0,
  });
}

/**
 * /answers (007 US2, research R13): newest answers, subject and topic chips, "Most liked" and word
 * search. Renders per request (it reads the URL query) over API data cached under the `cms` tag.
 */
export default async function AnswersPage({ params, searchParams }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const query = questionParams(await searchParams);
  const data = await getQuestions(query, locale);

  return (
    <>
      <EditMark pageId={data.page_id} />
      <AnswersView data={data} query={query} locale={locale} />
    </>
  );
}
