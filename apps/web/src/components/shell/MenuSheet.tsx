"use client";

import { X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { Link } from "@/i18n/navigation";
import { LanguageToggle } from "./LanguageToggle";
import type { NavItem } from "@/config/nav";
import { NavLinks } from "./NavLinks";
import { ThemeToggle } from "./ThemeToggle";

/** Mobile menu: a native modal <dialog> (focus trap, Esc to close, inert background). */
export function MenuSheet({ open, onClose, navItems }: { open: boolean; onClose: () => void; navItems: NavItem[] }) {
  const t = useTranslations();
  const ref = useRef<HTMLDialogElement>(null);
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    // the session the shell script asked for once per page load (005 research R2): no new request
    void (window as unknown as { mocSession?: Promise<unknown> }).mocSession?.then((user) => setSignedIn(!!user));
  }, []);

  useEffect(() => {
    const dialog = ref.current;
    if (open && dialog && !dialog.open) {
      if (typeof dialog.showModal === "function") dialog.showModal();
      else dialog.setAttribute("open", "");
    }
  }, [open]);

  if (!open) return null;

  return (
    // Backdrop click is a pointer convenience only; keyboard users close the native dialog with Esc.
    // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-noninteractive-element-interactions
    <dialog
      ref={ref}
      aria-label={t("common.menu")}
      onClose={onClose}
      onCancel={onClose}
      onClick={(event) => {
        if (event.target === ref.current) ref.current?.close(); // backdrop click
      }}
      className="m-0 mt-auto max-h-[85dvh] w-full max-w-none rounded-t-xl border border-border bg-surface p-0 text-text shadow-lg backdrop:bg-overlay/60 open:flex open:flex-col"
    >
      <div className="flex items-center justify-between border-b border-border px-4 py-2">
        <span className="font-semibold">{t("common.menu")}</span>
        <button
          type="button"
          onClick={() => ref.current?.close()}
          className="grid min-h-11 min-w-11 place-items-center rounded-md text-muted hover:bg-surface-2"
          aria-label={t("common.close")}
        >
          <X aria-hidden="true" className="size-5" />
        </button>
      </div>
      <nav aria-label={t("nav.primaryLabel")} className="overflow-y-auto px-3 py-3">
        <NavLinks items={navItems} variant="sheet" onNavigate={() => ref.current?.close()} />
        {signedIn ? (
          // 026a: Shreeji Tutorials and My account one tap from the phone Menu
          <ul className="mt-2 flex flex-col gap-1 border-t border-border pt-2">
            {(["/institute/work", "/me"] as const).map((href) => (
              <li key={href}>
                <Link
                  href={href}
                  prefetch={false}
                  onClick={() => ref.current?.close()}
                  className="flex min-h-11 items-center rounded-md px-3 text-lg font-medium text-muted hover:bg-surface-2 hover:text-text"
                >
                  {t(href === "/institute/work" ? "common.shreejiTutorials" : "common.myAccount")}
                </Link>
              </li>
            ))}
          </ul>
        ) : null}
      </nav>
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))]">
        <LanguageToggle className="border border-border" />
        <ThemeToggle showLabels />
      </div>
    </dialog>
  );
}
