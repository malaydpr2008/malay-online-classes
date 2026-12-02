import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { PathCard } from "@/components/courses/PathCard";
import type { Locale } from "@/i18n/routing";
import { getLearningPaths } from "@/lib/courses";
import { getSiteChrome } from "@/lib/cms";
import { pageMetadata } from "@/lib/seo";

type Props = { params: Promise<{ locale: Locale }> };

export const revalidate = 300;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "paths" });
  const chrome = await getSiteChrome(locale);
  return pageMetadata({
    locale,
    path: "/paths",
    title: t("title"),
    description: t("intro"),
    image: chrome?.cards.paths,
  });
}

/** /paths (US4-3): every published learning path. */
export default async function PathsPage({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("paths");
  const paths = await getLearningPaths(locale);
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <header className="mb-8 max-w-3xl">
        <h1 className="text-4xl font-extrabold tracking-heading text-text md:text-5xl">{t("title")}</h1>
        <p className="mt-3 text-lg text-muted">{t("intro")}</p>
      </header>
      {paths.length ? (
        <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {paths.map((path) => (
            <li key={path.slug}>
              <PathCard path={path} />
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-muted">{t("empty")}</p>
      )}
    </div>
  );
}
