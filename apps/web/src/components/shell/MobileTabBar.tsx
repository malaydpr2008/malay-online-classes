"use client";

import { BookOpen, GraduationCap, House, Menu, MessageCircleQuestion } from "lucide-react";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { isActivePath, type MenuSection } from "@/config/nav";
import { Link, usePathname } from "@/i18n/navigation";
import { MenuSheet } from "./MenuSheet";

const TABS = [
  { href: "/", labelKey: "home", Icon: House },
  { href: "/courses", labelKey: "courses", Icon: BookOpen },
  { href: "/answers", labelKey: "answers", Icon: MessageCircleQuestion },
  // account route: not prefetched, or its chunk would count against every page's JS budget
  { href: "/me/learning", labelKey: "myLearning", Icon: GraduationCap, prefetch: false },
] as const;

const itemClass =
  "flex min-h-14 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-md px-0.5 text-center text-[0.8125rem] leading-tight font-medium [overflow-wrap:anywhere]";

/**
 * Bottom tab bar for ≤ 768 px — mirrors the future mobile app's navigation. Labels 13 px (026b FR-007); the
 * Answers tab shows only while answers are published (FR-005).
 */
export function MobileTabBar({ sections, answers }: { sections: MenuSection[]; answers: boolean }) {
  const t = useTranslations();
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <>
      <nav
        aria-label={t("nav.tabBarLabel")}
        data-testid="mobile-tab-bar"
        className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden"
      >
        <div className="mx-auto flex h-16 max-w-lg items-stretch gap-1 px-2 py-1">
          {TABS.filter((tab) => answers || tab.href !== "/answers").map(({ href, labelKey, Icon, ...tab }) => {
            const active = isActivePath(pathname, href);
            return (
              <Link
                key={href}
                href={href}
                prefetch={"prefetch" in tab ? tab.prefetch : undefined}
                aria-current={active ? "page" : undefined}
                className={`${itemClass} ${active ? "text-text" : "text-muted hover:text-text"}`}
              >
                <Icon
                  aria-hidden="true"
                  className={`size-5 ${active ? "text-accent" : ""}`}
                  strokeWidth={active ? 2.4 : 2}
                />
                {t(`nav.${labelKey}`)}
              </Link>
            );
          })}
          <button
            type="button"
            onClick={() => setMenuOpen(true)}
            aria-haspopup="dialog"
            aria-expanded={menuOpen}
            className={`${itemClass} text-muted hover:text-text`}
          >
            <Menu aria-hidden="true" className="size-5" />
            {t("common.menu")}
          </button>
        </div>
      </nav>
      <MenuSheet open={menuOpen} onClose={() => setMenuOpen(false)} sections={sections} />
    </>
  );
}
