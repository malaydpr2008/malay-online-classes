import { Languages } from "lucide-react";
import { useTranslations } from "next-intl";

/** Shown on /hi pages whose content is not translated yet (same rule as CMS pages, FR-017). */
export function FallbackNotice() {
  const t = useTranslations("cms");
  return (
    <p
      role="note"
      data-testid="fallback-notice"
      className="mx-auto mt-6 flex max-w-6xl items-start gap-3 rounded-md border border-border bg-surface-2 px-4 py-3 text-sm text-text sm:px-6"
    >
      <Languages aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-muted" />
      {t("fallbackNotice")}
    </p>
  );
}
