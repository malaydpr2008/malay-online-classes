"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Link, usePathname } from "@/i18n/navigation";

// Kept deliberately tiny (home JS budget, research R12): plain fetch, native popover, no libraries.
// Kit classes arrive as strings from the server Header (016a): importing the kit here would ship every
// button variant to every page.
type SessionUser = { full_name?: string; email?: string; avatar_url?: string | null };
const SESSION = "/_allauth/browser/v1/auth/session";

function initials(user: SessionUser) {
  const source = user.full_name || user.email || "?";
  return source
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? "")
    .join("");
}

function csrf() {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]*)/)?.[1] ?? "";
}

export type AccountMenuClasses = { signIn: string; panel: string; item: string };

export function AccountMenu({ classes }: { classes: AccountMenuClasses }) {
  const t = useTranslations("common");
  const pathname = usePathname();
  const [user, setUser] = useState<SessionUser | null>(null);

  useEffect(() => {
    // asked once per page load by the shell script (enhance-script.ts, 005 research R2)
    void (window as unknown as { mocSession?: Promise<SessionUser | null> }).mocSession?.then(setUser);
  }, []);

  async function signOut() {
    await fetch("/_allauth/browser/v1/config", { credentials: "include" }); // ensures the CSRF cookie
    await fetch(SESSION, { method: "DELETE", credentials: "include", headers: { "X-CSRFToken": csrf() } });
    // full reload on purpose: clears every bit of signed-in client state
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign("/");
  }

  // fixed min width: swapping "Sign in" for the avatar never shifts the header (CLS 0)
  return (
    <div className="flex min-w-24 justify-end">
      {user ? (
        <>
          <button
            type="button"
            popoverTarget="account-menu"
            className="grid size-11 place-items-center overflow-hidden rounded-full bg-accent-soft text-sm font-bold text-text ring-1 ring-border hover:ring-border-strong"
          >
            {/* the name is the sr-only text: initials are decoration (WCAG 2.5.3, 016a axe sweep) */}
            <span className="sr-only">{t("accountMenu")}</span>
            {user.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element -- tiny avatar, avoids next/image runtime here
              <img src={user.avatar_url} alt="" width={44} height={44} className="size-11 object-cover" />
            ) : (
              <span aria-hidden="true">{initials(user)}</span>
            )}
          </button>
          <div id="account-menu" popover="auto" className={classes.panel}>
            <p className="truncate px-3 py-2 text-sm text-muted">{user.full_name || user.email}</p>
            <Link href="/me" className={classes.item}>
              {t("myAccount")}
            </Link>
            {/* 026a: an institute's people and families reach it in one tap, not through My account */}
            <Link href="/institute/work" prefetch={false} className={classes.item}>
              {t("shreejiTutorials")}
            </Link>
            <button type="button" onClick={signOut} className={classes.item}>
              {t("signOut")}
            </button>
          </div>
        </>
      ) : (
        // prefetch off: the sign-in page's JS (forms + auth client) must not count against every
        // page's budget; Next still prefetches on hover
        <Link
          prefetch={false}
          href={{ pathname: "/auth/login", query: pathname.startsWith("/auth") ? {} : { next: pathname } }}
          className={classes.signIn}
        >
          {t("signIn")}
        </Link>
      )}
    </div>
  );
}
