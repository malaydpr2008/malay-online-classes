import { Phone } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";

/**
 * "Add your phone number" (slice 019, research R1): server HTML, hidden for everyone, that the shell script
 * (`enhance-script.ts`, `phoneCard`) reveals once `window.mocSession` says this member has no phone and never
 * chose Later (`ask_phone`). It holds no personal data, so cached pages stay the same for everyone.
 * - Add (`[data-phone-add]`): a plain link to `/me/welcome`; the script adds `?next=` (the page being read).
 * - Later (`[data-phone-later]`): the script records it (`POST /api/v1/me/prompts/`) and hides the card for good.
 * Fixed at the bottom (above the phone tab bar; bottom end on wider screens), so showing it moves nothing (CLS).
 * Not a client component: the home JS budget doesn't move; the `welcome` messages are server-only.
 * Sign-up is not touched (owner D7): the card shows on whatever page sign-up returns to.
 */
export function PhoneCard() {
  const t = useTranslations("welcome");
  const locale = useLocale();
  const welcome = locale === "en" ? "/me/welcome" : `/${locale}/me/welcome`;
  return (
    // the wrapper carries no display class, so its `hidden` attribute really hides it
    <div
      hidden
      data-phone-card
      suppressHydrationWarning
      role="region"
      aria-labelledby="phone-card-title"
      className="fixed inset-x-4 bottom-[calc(4rem+env(safe-area-inset-bottom)+1rem)] z-50 md:inset-x-auto md:end-6 md:bottom-6 md:w-96"
    >
      <div className={cardClasses({ className: "flex gap-3 p-4 shadow-lg" })}>
        <Phone aria-hidden="true" className="mt-0.5 size-5 shrink-0 text-accent" />
        <div className="min-w-0 flex-1">
          <p id="phone-card-title" className="font-semibold text-text">
            {t("card.title")}
          </p>
          <p className="mt-1 text-sm text-muted">{t("card.body")}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {/* a plain link: the shell must not pull a client navigation component into every page */}
            <a href={welcome} data-phone-add suppressHydrationWarning className={buttonClasses({ size: "sm" })}>
              {t("card.add")}
            </a>
            <Button variant="ghost" size="sm" data-phone-later>
              {t("card.later")}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
