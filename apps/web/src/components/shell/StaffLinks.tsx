import { Pencil } from "lucide-react";
import { useTranslations } from "next-intl";
import { buttonClasses } from "@/components/ui/button";
import { menuItemClasses } from "@/components/ui/popover";

/**
 * The staff-only ways into the admin (slice 018b, research R2): server HTML, hidden for everyone, that the shell
 * script (`enhance-script.ts`, `staff`) reveals once `window.mocSession` says the person may open the admin.
 * - `[data-staff-menu]` (hidden): the "Admin workspace" item, cloned into the avatar menu (`#account-menu`).
 * - `[data-staff-edit]`: the floating "Edit this page" pill, bottom-left (above the phone tab bar, clear of the
 *   institute's WhatsApp button at the bottom right); the script sets its link from the API (may this person edit
 *   this page?) and shows it.
 * Nothing here is a client component: the home JS budget doesn't move (research R11); the `staff` messages are
 * server-only (not in `LocaleDocument`'s client namespaces).
 * The admin is not a Next route, so these are plain `<a>` elements.
 */
export function StaffLinks() {
  const t = useTranslations("staff");
  return (
    <>
      {/* not a <template>: the browser moves a template's children out of the DOM, so React's hydration would
          miss them (React error 418) and re-render the page, undoing the shell script's work */}
      <div hidden data-staff-menu>
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- the admin is Django, not a Next route */}
        <a href="/cms-admin/" className={menuItemClasses()} data-staff-link>
          {t("adminWorkspace")}
        </a>
      </div>
      {/* the wrapper carries no display class, so its `hidden` attribute really hides it */}
      <div
        hidden
        data-staff-edit
        suppressHydrationWarning
        className="fixed start-4 bottom-[calc(4rem+env(safe-area-inset-bottom)+1rem)] z-40 md:bottom-6"
      >
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- the admin is Django, not a Next route */}
        <a
          href="/cms-admin/"
          data-staff-edit-link
          suppressHydrationWarning
          className={buttonClasses({ variant: "outline", size: "sm", className: "min-h-11 bg-surface shadow-lg" })}
        >
          <Pencil aria-hidden="true" className="size-4" />
          {t("editThisPage")}
        </a>
      </div>
    </>
  );
}
