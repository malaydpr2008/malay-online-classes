import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { AnnouncementBar } from "@/blocks/AnnouncementBar";
import { groupNav, menuSections, type NavItem, PRIMARY_NAV } from "@/config/nav";
import type { SiteChrome } from "@/lib/cms";
import { Footer } from "./Footer";
import { Header } from "./Header";
import { MobileTabBar } from "./MobileTabBar";
import { PhoneCard } from "./PhoneCard";
import { SkipLink } from "./SkipLink";
import { StaffLinks } from "./StaffLinks";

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
  // 026b: Learn and Read in groups, empty sections out of the menus (the API says which have content)
  const navEntries = groupNav(navItems, chrome?.sections, { learn: t("learn"), read: t("read"), paths: t("paths") });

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
      <Header navEntries={navEntries} />
      {/* "Add your phone number" for members without one, revealed by the shell script (019): in the flow, so
          it pushes the page down and covers nothing */}
      <PhoneCard />
      {/* the footer (always last) carries the room for the fixed mobile tab bar, so nothing ends under it (016a) */}
      <main id="main" tabIndex={-1} className="outline-none">
        {children}
      </main>
      <Footer
        footer={chrome?.footer ?? null}
        settings={chrome?.settings ?? null}
        institute={chrome?.institute ?? null}
        navItems={navItems}
      />
      {/* the tab bar only hands these to the phone Menu: headed lists in the header's groups (026b) */}
      <MobileTabBar sections={menuSections(navEntries)} answers={chrome?.sections?.answers ?? true} />
      {/* staff-only admin links, revealed by the shell script (018b) */}
      <StaffLinks />
    </>
  );
}
