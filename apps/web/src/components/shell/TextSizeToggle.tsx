"use client";

import { useTranslations } from "next-intl";
import { useId, useSyncExternalStore } from "react";

// Site-wide text size (026b FR-008): the shell script applies `moc-text-size` to <html data-text-size> before first
// paint; this control stores the choice and applies it at once. Normal is no attribute.
const KEY = "moc-text-size";
const SIZES = [
  { value: "md", sample: "text-sm" },
  { value: "lg", sample: "text-base" },
  { value: "xl", sample: "text-lg" },
] as const;
const listeners = new Set<() => void>();

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function current(): string {
  return document.documentElement.dataset.textSize ?? "md";
}

function setSize(value: string) {
  const html = document.documentElement;
  if (value === "md") delete html.dataset.textSize;
  else html.dataset.textSize = value;
  try {
    localStorage.setItem(KEY, value);
  } catch {
    // private mode: applies for this page only
  }
  listeners.forEach((listener) => listener());
}

/** Normal / Large / Larger as a radio group with words (no icon-only choices, 026b finding 3). */
export function TextSizeToggle() {
  const t = useTranslations("textSize");
  const name = useId();
  const value = useSyncExternalStore(subscribe, current, () => undefined);

  return (
    <fieldset className="flex items-center rounded-md border border-border bg-surface p-0.5">
      <legend className="sr-only">{t("label")}</legend>
      {SIZES.map(({ value: size, sample }) => (
        <label
          key={size}
          className="relative flex min-h-11 cursor-pointer items-center gap-1.5 rounded-[6px] px-3 text-muted transition-colors duration-[var(--duration-fast)] has-[:checked]:bg-surface-2 has-[:checked]:text-text has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-focus"
        >
          <input
            type="radio"
            name={name}
            value={size}
            checked={value === size}
            onChange={() => setSize(size)}
            className="absolute inset-0 m-0 cursor-pointer appearance-none rounded-[6px] opacity-0"
          />
          <span aria-hidden="true" className={`font-semibold ${sample}`}>
            A
          </span>
          <span className="text-base font-medium">{t(size)}</span>
        </label>
      ))}
    </fieldset>
  );
}
