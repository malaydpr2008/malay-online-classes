import { Phone } from "lucide-react";
import { useLocale, useTranslations } from "next-intl";
import { Button, buttonClasses } from "@/components/ui/button";

/**
 * "Add your phone number" (slice 019, research R1): server HTML, hidden for everyone, that the shell script
 * (`enhance-script.ts`, `phoneCard`) reveals once `window.mocSession` says this member has no phone and never
 * chose Later (`ask_phone`). It holds no personal data, so cached pages stay the same for everyone.
 * - Add (`[data-phone-add]`): a plain link to `/me/welcome`; the script adds `?next=` (the page being read).
 * - Later (`[data-phone-later]`): the script records it (`POST /api/v1/me/prompts/`) and hides it for good.
 * A banner in the page flow under the header (owner, 2026-12-09): it pushes the page down and never covers
 * content, buttons or the staff links. Visitors never see it, so the public pages' layout (CLS) is unchanged.
 * Not a client component: the home JS budget doesn't move; the `welcome` messages are server-only.
 * Sign-up is not touched (owner D7): the banner shows on whatever page sign-up returns to.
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
      className="border-b border-info/40 bg-info-soft"
    >
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-6">
        <Phone aria-hidden="true" className="size-5 shrink-0 text-info" />
        <p className="min-w-0 flex-1 text-sm text-text">
          <span id="phone-card-title" className="font-semibold">
            {t("card.title")}
          </span>{" "}
          <span>{t("card.body")}</span>
        </p>
        <div className="flex gap-2">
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
  );
}
