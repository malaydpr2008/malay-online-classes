import { Languages } from "lucide-react";
import { useTranslations } from "next-intl";

/**
 * Shown when an item is served in the other language (slice 018d: both ways): it says which language
 * the content exists in, in the reader's language. Articles keep their own wording (`blog.onlyIn`).
 */
export function FallbackNotice({ language, article = false }: { language: "en" | "hi"; article?: boolean }) {
  const t = useTranslations(article ? "blog" : "cms");
  return (
    <p
      role="note"
      data-testid="fallback-notice"
      className="mx-4 mt-6 flex items-start gap-3 rounded-lg border border-info/40 bg-info-soft px-4 py-3 text-sm text-text sm:mx-6 lg:mx-auto lg:max-w-6xl"
    >
      <Languages aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-info" />
      {t(`onlyIn.${language}`)}
    </p>
  );
}
