import { useTranslations } from "next-intl";
import { CmsLink } from "@/components/cms/CmsLink";
import type { NavItem } from "@/config/nav";
import { Link } from "@/i18n/navigation";
import type { SiteChrome } from "@/lib/cms";
import { DevStatus } from "@moc/dev-status";
import { LocaleSwitchLink } from "./LanguageToggle";
import { Wordmark } from "./Wordmark";

type Footer = NonNullable<SiteChrome["footer"]>;
type Settings = SiteChrome["settings"];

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

export function Footer({
  footer,
  settings,
  navItems,
}: {
  footer: Footer | null;
  settings: Settings | null;
  navItems: NavItem[];
}) {
  const t = useTranslations();
  const year = new Date().getFullYear();
  const columns = footer?.columns.length ? footer.columns : [{ title: t("footer.explore"), links: navItems }];
  const contact = contactLinks(settings);

  return (
    <footer className="mt-16 border-t border-border bg-surface">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-[2fr_repeat(3,1fr)]">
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
