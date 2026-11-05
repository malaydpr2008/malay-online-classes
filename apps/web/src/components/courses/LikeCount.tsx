import { Heart } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";

/**
 * A course's public like count, or nothing below the threshold: the API sends null (006 FR-002).
 * Plain markup, no state: cards also render inside client components (`MyLearning`).
 */
export function LikeCount({ count }: { count: number | null | undefined }) {
  const t = useTranslations("course");
  const locale = useLocale();
  if (count === null || count === undefined) return null;
  return (
    <span data-testid="card-like-count" className="inline-flex items-center gap-1">
      <Heart aria-hidden="true" className="size-3.5" />
      <span aria-hidden="true">{new Intl.NumberFormat(locale, { notation: "compact" }).format(count)}</span>
      <span className="sr-only">{t("likes", { count })}</span>
    </span>
  );
}
