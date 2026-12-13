import { getTranslations } from "next-intl/server";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { getCentre } from "@/lib/institute-centre";
import { institutePaths } from "@/lib/setu-paths";

/**
 * The door of the institute service on the Shreeji Tutorials page (slice 026c US2): Register (while the brand's own
 * centre takes registrations), the joining slip, and one's own place. Server markup only; the words stay on the server.
 */
export async function InstituteDoor({ locale }: { locale: Locale }) {
  const [t, centre] = await Promise.all([getTranslations({ locale, namespace: "institute.door" }), getCentre()]);
  const entries = [
    ...(centre?.registration_open
      ? [{ href: institutePaths.register(), label: t("register"), hint: t("registerHint"), main: true }]
      : []),
    { href: institutePaths.join(), label: t("slip"), hint: t("slipHint"), main: false },
    { href: institutePaths.work(), label: t("mine"), hint: t("mineHint"), main: false },
  ];
  return (
    <section aria-labelledby="institute-door-title" className="mx-auto max-w-6xl px-4 py-8 sm:px-6" data-institute-door>
      <h2 id="institute-door-title" className="text-2xl font-bold tracking-heading text-text">
        {t("title")}
      </h2>
      <ul className="mt-4 grid gap-4 sm:grid-cols-3">
        {entries.map((entry) => (
          <li key={entry.href} className={cardClasses({ className: "flex flex-col gap-3 p-5" })}>
            <p className="text-muted">{entry.hint}</p>
            <Link
              href={entry.href}
              prefetch={false}
              className={buttonClasses({
                variant: entry.main ? "primary" : "outline",
                size: "lg",
                className: "mt-auto",
              })}
            >
              {entry.label}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
