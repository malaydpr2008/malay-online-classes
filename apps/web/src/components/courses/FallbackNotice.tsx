import { Languages } from "lucide-react";
import { useTranslations } from "next-intl";

/**
 * Shown on /hi pages whose content is not translated yet (same rule as CMS pages, FR-017). With
 * `language`, the content exists only in that language (a one-language article, ADR-0016).
 */
export function FallbackNotice({ language }: { language?: "en" | "hi" } = {}) {
  const t = useTranslations("cms");
  const tBlog = useTranslations("blog");
  return (
    <p
      role="note"
      data-testid="fallback-notice"
      className="mx-4 mt-6 flex items-start gap-3 rounded-lg border border-info/40 bg-info-soft px-4 py-3 text-sm text-text sm:mx-6 lg:mx-auto lg:max-w-6xl"
    >
      <Languages aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-info" />
      {language ? tBlog(`onlyIn.${language}`) : t("fallbackNotice")}
    </p>
  );
}
