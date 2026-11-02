import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";

// Text wordmark until the final logo is supplied (spec assumption).
export function Wordmark() {
  const t = useTranslations("common");
  return (
    <Link href="/" className="group inline-flex min-h-11 items-center gap-2.5 rounded-md">
      <span
        aria-hidden="true"
        className="grid size-9 place-items-center rounded-md bg-primary text-sm font-bold text-on-primary shadow-sm"
      >
        M
      </span>
      <span className="text-base leading-tight font-bold tracking-tight text-text">{t("siteName")}</span>
    </Link>
  );
}
