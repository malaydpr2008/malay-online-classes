import { useTranslations } from "next-intl";
import type { NavItem } from "@/config/nav";
import { AccountMenu } from "./AccountMenu";
import { LanguageToggle } from "./LanguageToggle";
import { NavLinks } from "./NavLinks";
import { ThemeToggle } from "./ThemeToggle";
import { Wordmark } from "./Wordmark";

export function Header({ navItems }: { navItems: NavItem[] }) {
  const t = useTranslations();
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-bg/85 backdrop-blur supports-[backdrop-filter]:bg-bg/70">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-4 px-4 sm:px-6">
        <Wordmark />
        <nav aria-label={t("nav.primaryLabel")} className="ml-4 hidden md:block">
          <NavLinks items={navItems} />
        </nav>
        <div className="ml-auto flex items-center gap-2">
          {/* wrappers (not utility overrides) hide desktop-only controls; the mobile menu sheet has its own */}
          <div className="hidden items-center gap-2 md:flex">
            <LanguageToggle />
            <ThemeToggle />
          </div>
          <AccountMenu />
        </div>
      </div>
    </header>
  );
}
