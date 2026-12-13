import type { ReactNode } from "react";
import { useFormatter, useTranslations } from "next-intl";
import { BlockStream } from "@/blocks/BlockStream";
import { FallbackNotice } from "@/components/courses/FallbackNotice";
import type { Locale } from "@/i18n/routing";
import type { CmsPage } from "@/lib/cms";

/**
 * A CMS page body. Pages that don't open with a hero get the title as their h1 (Legal pages add the
 * version line). A page served in the other language (`fallback`, either way since slice 018d) gets
 * a notice naming that language and `lang` on the content, so assistive tech and search engines
 * read it right (FR-023).
 */
export function CmsPageView({
  page,
  locale,
  preview = false,
  afterFirst,
}: {
  page: CmsPage;
  locale: Locale;
  preview?: boolean;
  afterFirst?: ReactNode;
}) {
  const t = useTranslations("cms");
  const format = useFormatter();
  const opensWithHero = page.body[0]?.type === "hero";

  return (
    <>
      {page.fallback && <FallbackNotice language={page.content_locale} />}
      <div lang={page.fallback ? page.content_locale : undefined} data-page-type={page.page_type}>
        {!opensWithHero && (
          <header className={`mx-auto px-4 pt-12 sm:px-6 ${page.legal ? "max-w-3xl" : "max-w-6xl"}`}>
            <h1 className="text-4xl font-extrabold tracking-heading text-text md:text-5xl">{page.title}</h1>
            {page.legal && (
              <p className="mt-2 text-sm text-muted">
                {t("legalMeta", {
                  version: page.legal.version,
                  date: format.dateTime(new Date(page.legal.last_updated), { dateStyle: "long" }),
                })}
              </p>
            )}
          </header>
        )}
        <BlockStream blocks={page.body} locale={locale} preview={preview} afterFirst={afterFirst} />
      </div>
    </>
  );
}
