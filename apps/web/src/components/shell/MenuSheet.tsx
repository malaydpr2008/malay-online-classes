"use client";

import { X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { LanguageToggle } from "./LanguageToggle";
import { type MenuSection, type NavItem } from "@/config/nav";
import { NavLinks } from "./NavLinks";
import { TextSizeToggle } from "./TextSizeToggle";
import { ThemeToggle } from "./ThemeToggle";

const HEADING = { learn: "learn", read: "read", institute: "institute", support: "support", more: "more" } as const;

/**
 * Mobile menu: a native modal <dialog> (focus trap, Esc to close, inert background). Headed lists in the header's
 * groups (Learn, Read, Shreeji Tutorials, Support us), then Settings: language, text size, theme (026b FR-003).
 */
export function MenuSheet({
  open,
  onClose,
  sections,
}: {
  open: boolean;
  onClose: () => void;
  sections: MenuSection[];
}) {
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
      <div className="overflow-y-auto">
        <nav aria-label={t("nav.primaryLabel")} className="flex flex-col gap-4 px-3 py-3">
          {withAccount(sections, signedIn, t).map(({ key, items }) => (
            <section key={key} aria-labelledby={`menu-${key}`}>
              <h2 id={`menu-${key}`} className="px-3 pb-1 text-base font-semibold text-muted">
                {t(`nav.${HEADING[key]}`)}
              </h2>
              <NavLinks items={items} variant="sheet" onNavigate={() => ref.current?.close()} />
            </section>
          ))}
        </nav>
        <section
          aria-labelledby="menu-settings"
          className="flex flex-col gap-3 border-t border-border px-6 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))]"
        >
          <h2 id="menu-settings" className="text-base font-semibold text-muted">
            {t("nav.settings")}
          </h2>
          <LanguageToggle className="self-start border border-border" />
          <div className="flex flex-col gap-1.5">
            <p className="text-base font-medium">{t("textSize.label")}</p>
            <TextSizeToggle />
          </div>
          <div className="flex flex-col gap-1.5">
            <p className="text-base font-medium">{t("theme.label")}</p>
            <ThemeToggle showLabels />
          </div>
        </section>
      </div>
    </dialog>
  );
}

type Translate = ReturnType<typeof useTranslations>;

// 026a: My Shreeji Tutorials and My account one tap from the phone Menu once signed in (account routes: not
// prefetched, or their chunks would load with the Menu)
function withAccount(sections: MenuSection[], signedIn: boolean, t: Translate): MenuSection[] {
  if (!signedIn) return sections;
  const work: NavItem = {
    label: t("common.myShreejiTutorials"),
    href: "/institute/work",
    external: false,
    prefetch: false,
  };
  const account: NavItem = { label: t("common.myAccount"), href: "/me", external: false, prefetch: false };
  const result = sections.map((section) =>
    section.key === "institute" ? { ...section, items: [...section.items, work] } : section,
  );
  if (!result.some((section) => section.key === "institute")) {
    const at = result.findIndex((section) => section.key === "support" || section.key === "more");
    result.splice(at < 0 ? result.length : at, 0, { key: "institute", items: [work] });
  }
  const more = result.find((section) => section.key === "more");
  if (more) more.items = [...more.items, account];
  else result.push({ key: "more", items: [account] });
  return result;
}
