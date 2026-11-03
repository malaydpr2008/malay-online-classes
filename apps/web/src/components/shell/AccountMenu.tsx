"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { buttonClasses } from "@/components/ui/button";
import { Link, usePathname } from "@/i18n/navigation";

// Kept deliberately tiny (home JS budget, research R12): plain fetch, native popover, no libraries.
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

export function AccountMenu() {
  const t = useTranslations("common");
  const pathname = usePathname();
  const [user, setUser] = useState<SessionUser | null>(null);

  useEffect(() => {
    // 200 with `user: null` for visitors (allauth's session endpoint answers 401, a console error per page)
    fetch("/api/v1/me/session/", { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((body) => setUser(body?.user ?? null))
      .catch(() => setUser(null));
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
            aria-label={t("accountMenu")}
            className="grid size-11 place-items-center overflow-hidden rounded-full bg-primary text-sm font-bold text-on-primary"
          >
            {user.avatar_url ? (
              // eslint-disable-next-line @next/next/no-img-element -- tiny avatar, avoids next/image runtime here
              <img src={user.avatar_url} alt="" width={44} height={44} className="size-11 object-cover" />
            ) : (
              initials(user)
            )}
          </button>
          <div
            id="account-menu"
            popover="auto"
            className="mt-2 min-w-56 rounded-lg border border-border bg-surface p-2 text-text shadow-lg [position-area:bottom_span-left]"
          >
            <p className="truncate px-3 py-2 text-sm text-muted">{user.full_name || user.email}</p>
            <Link href="/me" className="flex min-h-11 items-center rounded-md px-3 hover:bg-surface-2">
              {t("myAccount")}
            </Link>
            <button
              type="button"
              onClick={signOut}
              className="flex min-h-11 w-full items-center rounded-md px-3 text-left hover:bg-surface-2"
            >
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
          className={buttonClasses({ variant: "primary", size: "sm", className: "min-h-11" })}
        >
          {t("signIn")}
        </Link>
      )}
    </div>
  );
}
