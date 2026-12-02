import { Search } from "lucide-react";
import { useTranslations } from "next-intl";
import type { NavItem } from "@/config/nav";
import { Link } from "@/i18n/navigation";
import { AccountMenu } from "./AccountMenu";
import { LanguageToggle } from "./LanguageToggle";
import { NavLinks } from "./NavLinks";
import { ThemeToggle } from "./ThemeToggle";
import { buttonClasses } from "@/components/ui/button";
import { menuItemClasses, popoverClasses } from "@/components/ui/popover";
import { Wordmark } from "./Wordmark";

// Computed here (server) and passed as strings, so the kit never enters the shell's client chunk (016a).
const ACCOUNT_MENU = {
  signIn: buttonClasses({ variant: "primary", size: "sm", className: "min-h-11 whitespace-nowrap" }),
  panel: popoverClasses("mt-2 [position-area:bottom_span-left]"),
  item: menuItemClasses(),
};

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
          {/* Search (slice 010, research R1): a link to /search that client navigation opens as a dialog;
              not prefetched (its chunk loads on first use); the shell script binds / and Ctrl/⌘+K to it */}
          <Link
            href="/search"
            prefetch={false}
            data-search-trigger=""
            data-enhance="search"
            aria-keyshortcuts="/ Control+K Meta+K"
            title={t("search.shortcutHint")}
            className="flex size-11 items-center justify-center rounded-lg text-muted hover:bg-surface-2 hover:text-text focus-visible:outline-2 focus-visible:outline-focus"
          >
            <Search aria-hidden="true" className="size-5" />
            <span className="sr-only">{t("nav.search")}</span>
          </Link>
          {/* wrappers (not utility overrides) hide desktop-only controls; the mobile menu sheet has its own */}
          <div className="hidden items-center gap-2 md:flex">
            <LanguageToggle />
            <ThemeToggle />
          </div>
          <AccountMenu classes={ACCOUNT_MENU} />
        </div>
      </div>
    </header>
  );
}
