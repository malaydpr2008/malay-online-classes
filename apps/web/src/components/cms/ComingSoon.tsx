import { Hourglass } from "lucide-react";
import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";

/** "Coming soon" for sections that are linked from the shell but not built yet (config/upcoming-routes.ts). */
export function ComingSoon({ section }: { section: string }) {
  const t = useTranslations("comingSoon");
  return (
    <section
      data-testid="coming-soon"
      className="mx-auto flex max-w-2xl flex-col items-center px-4 py-20 text-center sm:px-6 md:py-28"
    >
      <span className="grid size-14 place-items-center rounded-xl bg-accent-soft text-text shadow-sm">
        <Hourglass aria-hidden="true" className="size-7" />
      </span>
      <p className="mt-6 text-sm font-semibold tracking-wide text-muted uppercase">{t("eyebrow")}</p>
      <h1 className="mt-2 text-3xl font-bold text-text md:text-4xl">{t("title", { section })}</h1>
      <p className="mt-4 text-lg text-muted">{t("body")}</p>
      <Link href="/" className={buttonClasses({ variant: "primary", size: "lg", className: "mt-8" })}>
        {t("backHome")}
      </Link>
    </section>
  );
}
