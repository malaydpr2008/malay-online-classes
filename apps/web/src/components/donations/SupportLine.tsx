import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";

/**
 * "Liked this course? Support free classes" at the end of a course's last lesson (016 research R7). One line of
 * static server HTML of fixed size: no data, no script, no layout shift. Course pages keep slice 009's SupportCard.
 */
export function SupportLine() {
  const t = useTranslations("donate.supportLine");
  return (
    <p data-testid="support-line" className="mt-4 text-center text-sm text-muted sm:text-end">
      {t("text")}{" "}
      <Link
        href="/donate"
        prefetch={false}
        className="inline-flex min-h-11 items-center font-semibold text-text underline underline-offset-4 hover:text-muted"
      >
        {t("cta")}
      </Link>
    </p>
  );
}
