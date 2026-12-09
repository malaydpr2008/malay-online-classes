import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import * as ld from "@/lib/jsonld";
import { notFound, permanentRedirect } from "next/navigation";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { BlockStream } from "@/blocks/BlockStream";
import { CatalogBrowser } from "@/components/courses/CatalogBrowser";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import {
  catalogQuery,
  getCatalog,
  getSubject,
  hasCatalogFilters,
  resolveRedirect,
  type SearchParams,
} from "@/lib/courses";
import { pageMetadata } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale; subject: string }>; searchParams: Promise<SearchParams> };

export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const { locale, subject: slug } = await params;
  const subject = await getSubject(slug, locale);
  if (!subject) return {};
  return pageMetadata({
    locale,
    path: `/subjects/${slug}`,
    title: subject.seo.title,
    description: subject.seo.description,
    image: subject.seo.image,
    translations: subject.translations,
    fallback: subject.fallback,
    contentLocale: subject.content_locale,
    noindex: hasCatalogFilters(await searchParams),
  });
}

/** /subjects/[subject] (US3-7): the subject's introduction and the catalog with the subject fixed. */
export default async function SubjectPage({ params, searchParams }: Props) {
  const { locale, subject: slug } = await params;
  setRequestLocale(locale);
  const subject = await getSubject(slug, locale);
  if (!subject) {
    const target = await resolveRedirect(`/subjects/${slug}`, locale);
    if (target) permanentRedirect(target);
    notFound();
  }
  const t = await getTranslations("catalog");
  const basePath = `/subjects/${slug}`;
  const catalog = await getCatalog(catalogQuery(await searchParams, { subject: slug }), locale);

  return (
    <>
      {subject.fallback && <FallbackNotice language={subject.content_locale} />}
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <nav aria-label={t("title")} className="mb-4 text-sm text-muted">
          <Link href="/courses" className="underline-offset-4 hover:underline">
            {t("title")}
          </Link>
        </nav>
        <header className="mb-8 max-w-3xl" lang={subject.fallback ? subject.content_locale : undefined}>
          <h1 className="text-4xl font-extrabold tracking-heading text-text md:text-5xl">{subject.name}</h1>
          {subject.short_description && <p className="mt-3 text-lg text-muted">{subject.short_description}</p>}
        </header>
        {subject.intro.length > 0 && (
          <div className="mb-10" lang={subject.fallback ? subject.content_locale : undefined}>
            <BlockStream blocks={subject.intro} locale={locale} nested />
          </div>
        )}
        <CatalogBrowser
          data={catalog}
          basePath={basePath}
          formAction={locale === "hi" ? `/hi${basePath}` : basePath}
          fixed={["subject"]}
        />
      </div>
      <JsonLd
        data={[
          ld.breadcrumbs(
            [
              { name: t("title"), path: "/courses" },
              { name: subject.name, path: `/subjects/${slug}` },
            ],
            locale,
          ),
        ]}
      />
    </>
  );
}
