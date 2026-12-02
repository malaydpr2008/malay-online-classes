"use client";

import { X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useEffect, useRef } from "react";
import { LanguageToggle } from "./LanguageToggle";
import type { NavItem } from "@/config/nav";
import { NavLinks } from "./NavLinks";
import { ThemeToggle } from "./ThemeToggle";

/** Mobile menu: a native modal <dialog> (focus trap, Esc to close, inert background). */
export function MenuSheet({ open, onClose, navItems }: { open: boolean; onClose: () => void; navItems: NavItem[] }) {
  const t = useTranslations();
  const ref = useRef<HTMLDialogElement>(null);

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
      </nav>
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))]">
        <LanguageToggle className="border border-border" />
        <ThemeToggle showLabels />
      </div>
    </dialog>
  );
}
