import { useLocale, useTranslations } from "next-intl";
import { CmsLink } from "@/components/cms/CmsLink";
import type { NavItem } from "@/config/nav";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import type { SiteChrome } from "@/lib/cms";
import { formatHours } from "@/lib/hours";
import { DevStatus } from "@moc/dev-status";
import { LocaleSwitchLink } from "./LanguageToggle";
import { Wordmark } from "./Wordmark";

type Footer = NonNullable<SiteChrome["footer"]>;
type Settings = SiteChrome["settings"];
type Institute = NonNullable<SiteChrome["institute"]>;

const linkClass = "inline-flex min-h-11 items-center text-muted hover:text-text md:min-h-8";

/** Contact and social links from the CMS site settings (only those that are filled in). */
function contactLinks(settings: Settings | null) {
  if (!settings) return [];
  const links: { key: string; href: string; label: string }[] = [];
  if (settings.whatsapp) links.push({ key: "whatsapp", href: `https://wa.me/${settings.whatsapp}`, label: "WhatsApp" });
  if (settings.phone)
    links.push({ key: "phone", href: `tel:${settings.phone.replace(/\s+/g, "")}`, label: settings.phone });
  if (settings.contact_email) {
    links.push({ key: "email", href: `mailto:${settings.contact_email}`, label: settings.contact_email });
  }
  if (settings.social.facebook) links.push({ key: "facebook", href: settings.social.facebook, label: "Facebook" });
  if (settings.social.youtube) links.push({ key: "youtube", href: settings.social.youtube, label: "YouTube" });
  if (settings.social.instagram) links.push({ key: "instagram", href: settings.social.instagram, label: "Instagram" });
  return links;
}

// The about cell is wider; the others share the rest (static classes, so Tailwind sees them).
const GRID: Record<number, string> = {
  2: "md:grid-cols-[2fr_1fr]",
  3: "md:grid-cols-[2fr_repeat(2,1fr)]",
  4: "md:grid-cols-[2fr_repeat(3,1fr)]",
  5: "md:grid-cols-2 lg:grid-cols-[2fr_repeat(4,1fr)]",
  6: "md:grid-cols-3 lg:grid-cols-[2fr_repeat(5,1fr)]",
};

/** "+91 94687 39118" for an Indian number in a wa.me link; other numbers keep their digits. */
function whatsappNumber(href: string): string | null {
  const digits = /wa\.me\/(\d+)/.exec(href)?.[1];
  if (!digits) return null;
  const indian = /^91(\d{5})(\d{5})$/.exec(digits);
  return indian ? `+91 ${indian[1]} ${indian[2]}` : `+${digits}`;
}

/** The partner institute's contact (slice 016, contracts/ui.md § Footer), apart from the site's own. */
function PartnerInstitute({ institute }: { institute: Institute }) {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const number = institute.whatsapp_href ? whatsappNumber(institute.whatsapp_href) : null;
  return (
    <div data-testid="footer-institute">
      <h2 className="mb-3 text-sm font-semibold text-text">{t("footer.partnerInstitute")}</h2>
      <div className="space-y-1 text-sm text-muted">
        <p className="font-semibold text-text">{institute.name}</p>
        {institute.address && <p className="whitespace-pre-line">{institute.address}</p>}
        {institute.hours && <p>{formatHours(institute.hours, locale, t("footer.everyDay"))}</p>}
      </div>
      {(institute.whatsapp_href || institute.phone) && (
        <ul className="mt-2 space-y-1 text-sm">
          {institute.whatsapp_href && (
            <li>
              <a href={institute.whatsapp_href} rel="noopener noreferrer" className={linkClass}>
                <span>
                  {t("footer.whatsapp")}
                  {number && (
                    <>
                      {" · "}
                      <span className="whitespace-nowrap">{number}</span>
                    </>
                  )}
                </span>
              </a>
            </li>
          )}
          {institute.phone && (
            <li>
              <a href={`tel:${institute.phone.replace(/\s+/g, "")}`} className={linkClass}>
                <span>
                  {t("footer.call")}
                  {" · "}
                  <span className="whitespace-nowrap">{institute.phone}</span>
                </span>
              </a>
            </li>
          )}
        </ul>
      )}
    </div>
  );
}

export function Footer({
  footer,
  settings,
  institute = null,
  navItems,
}: {
  footer: Footer | null;
  settings: Settings | null;
  institute?: Institute | null;
  navItems: NavItem[];
}) {
  const t = useTranslations();
  const year = new Date().getFullYear();
  const columns = footer?.columns.length ? footer.columns : [{ title: t("footer.explore"), links: navItems }];
  const contact = contactLinks(settings);
  const cells = 2 + columns.length + (institute ? 1 : 0);

  return (
    <footer
      // bottom room for the fixed mobile tab bar (4rem + 1px border + safe area), with a little to spare (016a FR-010)
      className="mt-16 border-t border-border bg-surface pb-[calc(4.5rem+env(safe-area-inset-bottom))] md:pb-0"
    >
      <div className={`mx-auto grid max-w-6xl gap-10 px-4 py-12 sm:px-6 ${GRID[cells] ?? GRID[4]}`}>
        <div className="space-y-3">
          <Wordmark />
          <p className="max-w-sm text-sm text-muted">{footer?.about || t("footer.about")}</p>
          {settings?.address && <p className="max-w-sm text-sm whitespace-pre-line text-muted">{settings.address}</p>}
        </div>
        {columns.map((column) => (
          <div key={column.title}>
            <h2 className="mb-3 text-sm font-semibold text-text">{column.title}</h2>
            <ul className="space-y-1 text-sm">
              {column.links.map((link) => (
                <li key={link.href}>
                  <CmsLink link={link} className={linkClass} />
                </li>
              ))}
            </ul>
          </div>
        ))}
        <div>
          <h2 className="mb-3 text-sm font-semibold text-text">{t("footer.followUs")}</h2>
          {contact.length > 0 ? (
            <ul className="space-y-1 text-sm">
              {contact.map((item) => (
                <li key={item.key}>
                  <a href={item.href} rel="noopener noreferrer" className={linkClass}>
                    {item.label}
                  </a>
                </li>
              ))}
            </ul>
          ) : (
            // placeholders until the official accounts are set in the CMS site settings
            <ul className="space-y-2 text-sm text-muted">
              <li>{t("footer.social.whatsapp")}</li>
              <li>{t("footer.social.facebook")}</li>
              <li>{t("footer.social.youtube")}</li>
            </ul>
          )}
        </div>
        {institute && <PartnerInstitute institute={institute} />}
      </div>
      <div className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-5 text-sm text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
            <p>{footer?.copyright ? footer.copyright.replace("{year}", String(year)) : t("footer.rights", { year })}</p>
            <Link href="/legal/terms" className="inline-flex min-h-11 items-center hover:text-text">
              {t("common.terms")}
            </Link>
            <Link href="/legal/privacy" className="inline-flex min-h-11 items-center hover:text-text">
              {t("common.privacy")}
            </Link>
          </div>
          <div className="flex items-center gap-4">
            {/* resolves to the real badge only when NEXT_PUBLIC_SHOW_DEV_STATUS=true (next.config.ts) */}
            <DevStatus />
            <nav aria-label={t("language.label")} className="flex gap-3">
              <LocaleSwitchLink locale="en" className="inline-flex min-h-11 items-center hover:text-text">
                {t("language.en")}
              </LocaleSwitchLink>
              <LocaleSwitchLink locale="hi" className="inline-flex min-h-11 items-center hover:text-text">
                {t("language.hi")}
              </LocaleSwitchLink>
            </nav>
          </div>
        </div>
      </div>
    </footer>
  );
}
