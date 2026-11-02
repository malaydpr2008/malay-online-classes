"use client";

import { Monitor, Moon, Sun } from "lucide-react";
import { useTranslations } from "next-intl";
import { useTheme } from "next-themes";
import { useId, useSyncExternalStore } from "react";

const OPTIONS = [
  { value: "light", Icon: Sun },
  { value: "dark", Icon: Moon },
  { value: "system", Icon: Monitor },
] as const;

/** Light / dark / system as an accessible radio group (stored in localStorage `theme`). */
export function ThemeToggle({ showLabels = false }: { showLabels?: boolean }) {
  const t = useTranslations("theme");
  const { theme, setTheme } = useTheme();
  const name = useId();
  // The stored theme is only known on the client: render "unchecked" on the server and during
  // hydration, then the real value (hydration-safe, no setState-in-effect).
  const mounted = useSyncExternalStore(
    () => () => {},
    () => true,
    () => false,
  );
  const current = mounted ? (theme ?? "system") : undefined;

  return (
    <fieldset className="flex items-center rounded-md border border-border bg-surface p-0.5">
      <legend className="sr-only">{t("label")}</legend>
      {OPTIONS.map(({ value, Icon }) => (
        <label
          key={value}
          title={t(value)}
          className="relative flex min-h-10 min-w-10 cursor-pointer items-center justify-center gap-2 rounded-[6px] px-2 text-muted transition-colors duration-[var(--duration-fast)] has-[:checked]:bg-surface-2 has-[:checked]:text-text has-[:focus-visible]:outline-3 has-[:focus-visible]:outline-focus"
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
          {showLabels ? <span className="text-sm font-medium">{t(value)}</span> : null}
        </label>
      ))}
    </fieldset>
  );
}
