import { Languages } from "lucide-react";
import { useFormatter, useTranslations } from "next-intl";
import { BlockStream } from "@/blocks/BlockStream";
import type { Locale } from "@/i18n/routing";
import type { CmsPage } from "@/lib/cms";

/**
 * A CMS page body. Pages that don't open with a hero get the title as their h1 (Legal pages add the
 * version line). A Hindi request served in English (`fallback`) gets a Hindi notice and `lang="en"`
 * on the content, so assistive tech and search engines read it as English (FR-023).
 */
export function CmsPageView({ page, locale, preview = false }: { page: CmsPage; locale: Locale; preview?: boolean }) {
  const t = useTranslations("cms");
  const format = useFormatter();
  const opensWithHero = page.body[0]?.type === "hero";

  return (
    <>
      {page.fallback && (
        <p
          role="note"
          data-testid="fallback-notice"
          className="mx-4 mt-6 flex items-start gap-3 rounded-lg border border-info/40 bg-info-soft px-4 py-3 text-sm text-text sm:mx-6 lg:mx-auto lg:max-w-6xl"
        >
          <Languages aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-info" />
          {t("fallbackNotice")}
        </p>
      )}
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
        <BlockStream blocks={page.body} locale={locale} preview={preview} />
      </div>
    </>
  );
}
