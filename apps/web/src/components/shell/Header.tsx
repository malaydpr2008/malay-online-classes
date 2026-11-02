import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";
import { LanguageToggle } from "./LanguageToggle";
import { NavLinks } from "./NavLinks";
import { ThemeToggle } from "./ThemeToggle";
import { Wordmark } from "./Wordmark";

export function Header() {
  const t = useTranslations();
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-bg/85 backdrop-blur supports-[backdrop-filter]:bg-bg/70">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-4 px-4 sm:px-6">
        <Wordmark />
        <nav aria-label={t("nav.primaryLabel")} className="ml-4 hidden md:block">
          <NavLinks />
        </nav>
        <div className="ml-auto flex items-center gap-2">
          {/* wrappers (not utility overrides) hide desktop-only controls; the mobile menu sheet has its own */}
          <div className="hidden items-center gap-2 md:flex">
            <LanguageToggle />
            <ThemeToggle />
          </div>
          <Link href="/auth/login" className={buttonClasses({ variant: "primary", size: "sm", className: "min-h-11" })}>
            {t("common.signIn")}
          </Link>
        </div>
      </div>
    </header>
  );
}
