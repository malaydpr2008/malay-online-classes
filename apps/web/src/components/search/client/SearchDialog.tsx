"use client";

import { useTranslations } from "next-intl";
import { useEffect, useEffectEvent, useRef } from "react";
import { useRouter } from "@/i18n/navigation";
import type { Locale } from "@/lib/search/api";
import { SearchBox } from "./SearchBox";

/**
 * The search dialog over the current page (slice 010 US1, research R1): `/search` reached by client
 * navigation is intercepted into this slot. A native modal <dialog> traps focus, closes on Escape and
 * sits in the top layer; on phones it fills the screen. Closing goes back in history (the URL was
 * `/search`) and returns focus to the header's search control.
 */
export function SearchDialog({ locale }: { locale: Locale }) {
  const t = useTranslations("search");
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const leave = useEffectEvent(() => router.back());

  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (!element.open) element.showModal();
    const onCancel = (event: Event) => {
      event.preventDefault(); // Escape: leave through history so the URL matches
      leave();
    };
    const onBackdrop = (event: MouseEvent) => {
      if (event.target === element) leave(); // the backdrop, outside the panel
    };
    element.addEventListener("cancel", onCancel);
    element.addEventListener("click", onBackdrop);
    return () => {
      element.removeEventListener("cancel", onCancel);
      element.removeEventListener("click", onBackdrop);
      // unmounted by Back, a chosen result or close(): the page underneath gets focus back
      document.querySelector<HTMLElement>("[data-search-trigger]")?.focus({ preventScroll: true });
    };
  }, []);

  const close = () => router.back();

  return (
    <dialog
      ref={dialog}
      data-search-dialog=""
      aria-label={t("dialogLabel")}
      className="m-0 h-dvh max-h-none w-screen max-w-none bg-bg p-0 text-text backdrop:bg-overlay/60 md:mx-auto md:mt-[10vh] md:h-auto md:max-h-[75vh] md:w-full md:max-w-2xl md:rounded-xl md:border md:border-border md:shadow-xl"
    >
      <div className="flex h-full flex-col gap-2 overflow-y-auto p-4 md:max-h-[75vh]">
        <div className="flex items-start gap-2">
          <div className="min-w-0 flex-1">
            <SearchBox locale={locale} mode="dialog" />
          </div>
          <button
            type="button"
            onClick={close}
            className="flex size-12 shrink-0 items-center justify-center rounded-lg text-muted hover:bg-surface-2 hover:text-text"
          >
            {/* inline, not lucide's X: the shell's menu uses it, and sharing it grows the shell chunk */}
            <svg
              aria-hidden="true"
              viewBox="0 0 24 24"
              className="size-5"
              fill="none"
              stroke="currentColor"
              strokeWidth={2}
              strokeLinecap="round"
            >
              <path d="M18 6 6 18M6 6l12 12" />
            </svg>
            <span className="sr-only">{t("close")}</span>
          </button>
        </div>
        <p className="hidden px-1 text-xs text-muted md:block">{t("shortcutHint")}</p>
      </div>
    </dialog>
  );
}
