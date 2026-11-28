import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { AnnouncementBar } from "@/blocks/AnnouncementBar";
import { menuOrder, type NavItem, PRIMARY_NAV } from "@/config/nav";
import type { SiteChrome } from "@/lib/cms";
import { Footer } from "./Footer";
import { Header } from "./Header";
import { MobileTabBar } from "./MobileTabBar";
import { SkipLink } from "./SkipLink";

/**
 * Header, main landmark, footer and mobile tab bar shared by every page. Navigation, footer and the
 * site-wide announcement come from the CMS (slice 002); without it the built-in navigation is used.
 */
export function SiteShell({ children, chrome = null }: { children: ReactNode; chrome?: SiteChrome | null }) {
  const t = useTranslations("nav");
  const navItems: NavItem[] = chrome?.navigation.length
    ? chrome.navigation
    : PRIMARY_NAV.map((item) => ({ label: t(item.labelKey), href: item.href, external: false }));
  const announcement = chrome?.announcement;

  return (
    <>
      <SkipLink />
      {announcement && (
        <AnnouncementBar
          dismissKey={announcement.id}
          message={announcement.message}
          link={announcement.link}
          level={announcement.level}
          dismissible={announcement.dismissible}
        />
      )}
      <Header navItems={navItems} />
      {/* bottom padding keeps content clear of the fixed mobile tab bar (4rem + 1px border + safe area), with room to spare */}
      <main id="main" tabIndex={-1} className="pb-[calc(4.5rem+env(safe-area-inset-bottom))] outline-none md:pb-0">
        {children}
      </main>
      <Footer
        footer={chrome?.footer ?? null}
        settings={chrome?.settings ?? null}
        institute={chrome?.institute ?? null}
        navItems={navItems}
      />
      {/* the tab bar only hands these to the phone Menu, which leads with Shreeji Tutorials and Donate */}
      <MobileTabBar navItems={menuOrder(navItems)} />
    </>
  );
}
