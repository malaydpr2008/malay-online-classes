import { Search, SlidersHorizontal } from "lucide-react";
import { useTranslations } from "next-intl";
import type { NavEntry } from "@/config/nav";
import { Link } from "@/i18n/navigation";
import { AccountMenu } from "./AccountMenu";
import { LanguageToggle } from "./LanguageToggle";
import { NavMenu } from "./NavMenu";
import { TextSizeToggle } from "./TextSizeToggle";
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

// Group panels (026b): under their button, growing to the right; 16 px rows (FR-007).
const NAV_MENU = {
  panel: popoverClasses("mt-2 [position-area:bottom_span-right]"),
  item: menuItemClasses("aria-[current=page]:bg-surface-2"),
  // top-level links and group buttons; strings from the server so they stay out of every page's JS (budget)
  top: "flex min-h-11 items-center gap-1 rounded-md px-3 text-base font-medium whitespace-nowrap transition-colors duration-[var(--duration-fast)] [&[aria-expanded=true]>span]:-rotate-135",
  on: "bg-surface-2 text-text",
  off: "text-muted hover:bg-surface-2 hover:text-text",
};

export function Header({ navEntries }: { navEntries: NavEntry[] }) {
  const t = useTranslations();
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-bg/85 backdrop-blur supports-[backdrop-filter]:bg-bg/70">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-2 px-3 sm:gap-4 sm:px-6">
        <Wordmark />
        <nav aria-label={t("nav.primaryLabel")} className="ml-4 hidden md:block">
          <NavMenu entries={navEntries} classes={NAV_MENU} />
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
            {/* Display (026b): text size and theme, with words, out of the header row */}
            <button
              type="button"
              popoverTarget="display-menu"
              title={t("display.label")}
              className="flex size-11 items-center justify-center rounded-lg text-muted hover:bg-surface-2 hover:text-text focus-visible:outline-2 focus-visible:outline-focus"
            >
              <SlidersHorizontal aria-hidden="true" className="size-5" />
              <span className="sr-only">{t("display.label")}</span>
            </button>
            <div
              id="display-menu"
              popover="auto"
              role="dialog"
              aria-label={t("display.label")}
              className={popoverClasses("mt-2 p-4 [position-area:bottom_span-left]")}
            >
              <div className="flex flex-col gap-4">
                <div className="flex flex-col gap-2">
                  <p className="text-base font-semibold">{t("textSize.label")}</p>
                  <TextSizeToggle />
                </div>
                <div className="flex flex-col gap-2">
                  <p className="text-base font-semibold">{t("theme.label")}</p>
                  <ThemeToggle showLabels />
                </div>
              </div>
            </div>
          </div>
          <AccountMenu classes={ACCOUNT_MENU} />
        </div>
      </div>
    </header>
  );
}
