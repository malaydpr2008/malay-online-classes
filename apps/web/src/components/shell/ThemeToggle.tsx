"use client";

import { Monitor, Moon, Sun } from "lucide-react";
import { useTranslations } from "next-intl";
import { useId, useSyncExternalStore } from "react";

// The theme is applied by the shell script (enhance-script.ts) before first paint and on changes;
// this control only stores the choice and asks the script to apply it.
const KEY = "theme";
const listeners = new Set<() => void>();

function subscribe(listener: () => void) {
  listeners.add(listener);
  addEventListener("storage", listener);
  return () => {
    listeners.delete(listener);
    removeEventListener("storage", listener);
  };
}

function stored(): string {
  try {
    return localStorage.getItem(KEY) ?? "system";
  } catch {
    return "system";
  }
}

function setTheme(value: string) {
  try {
    localStorage.setItem(KEY, value);
  } catch {
    // private mode: applies for this page only
  }
  (window as unknown as { mocTheme?: () => void }).mocTheme?.();
  listeners.forEach((listener) => listener());
}

const OPTIONS = [
  { value: "light", Icon: Sun },
  { value: "dark", Icon: Moon },
  { value: "system", Icon: Monitor },
] as const;

/** Light / dark / system as an accessible radio group (stored in localStorage `theme`). */
export function ThemeToggle({ showLabels = false }: { showLabels?: boolean }) {
  const t = useTranslations("theme");
  const name = useId();
  // The stored theme is only known on the client: "unchecked" on the server and during hydration.
  const current = useSyncExternalStore(subscribe, stored, () => undefined);

  return (
    <fieldset className="flex items-center rounded-md border border-border bg-surface p-0.5">
      <legend className="sr-only">{t("label")}</legend>
      {OPTIONS.map(({ value, Icon }) => (
        <label
          key={value}
          title={t(value)}
          className="relative flex min-h-11 min-w-11 cursor-pointer items-center justify-center gap-2 rounded-[6px] px-2 text-muted transition-colors duration-[var(--duration-fast)] has-[:checked]:bg-surface-2 has-[:checked]:text-text has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-focus"
        >
          <input
            type="radio"
            name={name}
            value={value}
            checked={current === value}
            onChange={() => setTheme(value)}
            // covers the whole option: a real click target that stays screen-reader friendly
            className="absolute inset-0 m-0 cursor-pointer appearance-none rounded-[6px] opacity-0"
            aria-label={t(value)}
          />
          <Icon aria-hidden="true" className="size-4" />
          {showLabels ? <span className="text-base font-medium">{t(value)}</span> : null}
        </label>
      ))}
    </fieldset>
  );
}
