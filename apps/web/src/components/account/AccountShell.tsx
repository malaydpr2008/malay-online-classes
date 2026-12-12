"use client";

import { useTranslations } from "next-intl";
import { createContext, type ReactNode, useContext, useEffect, useState } from "react";
import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { getMe, type Me } from "@/lib/me";
import { Skeleton } from "@/components/ui/skeleton";

const MeContext = createContext<{ me: Me; setMe: (me: Me) => void } | null>(null);

export function useMe() {
  const value = useContext(MeContext);
  if (!value) throw new Error("useMe() outside <AccountShell>");
  return value;
}

const SECTIONS = [
  { href: "/me", key: "profile" },
  { href: "/me/security", key: "security" },
  { href: "/me/privacy", key: "privacy" },
  { href: "/me/learning", key: "learning" },
  { href: "/me/questions", key: "questions" },
] as const;

/** Requires sign-in (anonymous → /auth/login?next=…) and renders the account sub-navigation. */
export function AccountShell({ children }: { children: ReactNode }) {
  const t = useTranslations("me");
  const pathname = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);

  useEffect(() => {
    getMe().then((result) => {
      if (result) return setMe(result);
      router.replace({ pathname: "/auth/login", query: { next: window.location.pathname + window.location.search } });
    });
  }, [router]);

  return (
    <section className="mx-auto w-full max-w-4xl px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-bold text-text">{t("title")}</h1>
      {/* 026a: the parts wrap onto more lines, so on a phone all of them are seen (no sideways strip) */}
      <nav aria-label={t("title")} className="mt-6 flex flex-wrap gap-1 border-b border-border pb-2">
        {SECTIONS.map(({ href, key }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={`inline-flex min-h-11 items-center rounded-md px-3 text-base font-semibold whitespace-nowrap ${
                active ? "bg-accent-soft text-text" : "text-muted hover:bg-surface-2 hover:text-text"
              }`}
            >
              {t(`nav.${key}`)}
            </Link>
          );
        })}
      </nav>
      <div className="mt-8">
        {me ? (
          <MeContext.Provider value={{ me, setMe }}>{children}</MeContext.Provider>
        ) : (
          <div aria-busy="true">
            {/* the status text stays for screen readers; the form-shaped placeholder is for everyone else */}
            <p role="status" className="sr-only">
              {t("loading")}
            </p>
            <div aria-hidden="true" className="max-w-xl space-y-5">
              <Skeleton className="h-6 w-48" />
              {[0, 1, 2].map((i) => (
                <div key={i} className="space-y-2">
                  <Skeleton className="w-32" />
                  <Skeleton className="h-12 rounded-md" />
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
