import { HeartHandshake } from "lucide-react";
import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import { cardClasses } from "@/components/ui/card";
import { buttonClasses } from "@/components/ui/button";

/**
 * "Support free learning" after a course's content (slice 009 US5, docs/02 course page item 6).
 * Static server HTML of fixed size: no data, no script, no layout shift. Links to the Donate page.
 */
export function SupportCard() {
  const t = useTranslations("donate.support");
  return (
    <aside
      data-testid="support-card"
      aria-labelledby="support-card-title"
      className={cardClasses({
        className: "mt-12 flex flex-col gap-4 p-6 sm:flex-row sm:items-center sm:justify-between",
      })}
    >
      <div className="flex gap-4">
        <HeartHandshake aria-hidden="true" className="mt-1 size-6 shrink-0 text-accent" />
        <div>
          <h2 id="support-card-title" className="text-lg font-semibold text-text">
            {t("title")}
          </h2>
          <p className="mt-1 text-muted">{t("body")}</p>
        </div>
      </div>
      <Link
        href="/donate"
        prefetch={false}
        className={buttonClasses({ variant: "outline", className: "shrink-0 self-start sm:self-auto" })}
      >
        {t("cta")}
      </Link>
    </aside>
  );
}
