"use client";

import { type ReactNode, useEffect, useId, useRef, useState } from "react";

export type MenuOption<T> = { value: T; label: string };

/**
 * A player menu (speed, quality, captions): a button that opens a `menu` of `menuitemradio`s.
 * Arrow keys move, Enter/Space choose, Esc closes and returns focus (WAI-ARIA menu button).
 */
export function Menu<T extends string | number>({
  label,
  icon,
  valueLabel,
  options,
  current,
  onSelect,
  onOpenChange,
}: {
  label: string;
  icon: ReactNode;
  valueLabel?: string;
  options: MenuOption<T>[];
  current: T;
  onSelect: (value: T) => void;
  onOpenChange?: (open: boolean) => void;
}) {
  const [open, setOpen] = useState(false);
  const [maxHeight, setMaxHeight] = useState<number | undefined>(undefined);
  const id = useId();
  const button = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLUListElement>(null);

  function setMenu(next: boolean) {
    if (next && button.current) {
      // phones: the player is ~200 px tall, so the menu fits the space above its button and scrolls
      const player = button.current.closest(".video-player") ?? document.body;
      const room = button.current.getBoundingClientRect().top - player.getBoundingClientRect().top - 8;
      setMaxHeight(Math.max(120, room));
    }
    setOpen(next);
    onOpenChange?.(next);
  }

  useEffect(() => {
    if (!open) return;
    const items = list.current?.querySelectorAll<HTMLElement>('[role="menuitemradio"]');
    const checked = list.current?.querySelector<HTMLElement>('[aria-checked="true"]');
    (checked ?? items?.[0])?.focus();
    function outside(event: PointerEvent) {
      const target = event.target as Node;
      if (!list.current?.contains(target) && !button.current?.contains(target)) {
        setOpen(false);
        onOpenChange?.(false);
      }
    }
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [open, onOpenChange]);

  function onKeyDown(event: React.KeyboardEvent<HTMLUListElement>) {
    const items = Array.from(list.current?.querySelectorAll<HTMLElement>('[role="menuitemradio"]') ?? []);
    const index = items.indexOf(document.activeElement as HTMLElement);
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      items[(index + step + items.length) % items.length]?.focus();
    } else if (event.key === "Home" || event.key === "End") {
      event.preventDefault();
      items[event.key === "Home" ? 0 : items.length - 1]?.focus();
    } else if (event.key === "Escape" || event.key === "Tab") {
      if (event.key === "Escape") event.preventDefault();
      setMenu(false);
      button.current?.focus();
    }
  }

  return (
    <div className="relative">
      <button
        ref={button}
        type="button"
        className="video-control"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        aria-label={valueLabel ? `${label}: ${valueLabel}` : label}
        onClick={() => setMenu(!open)}
      >
        {icon}
      </button>
      {open && (
        <ul
          ref={list}
          id={id}
          role="menu"
          aria-label={label}
          onKeyDown={onKeyDown}
          style={{ maxHeight }}
          className="absolute end-0 bottom-full z-20 mb-2 min-w-36 overflow-y-auto overscroll-contain rounded-lg bg-video/90 py-1 text-sm text-on-video shadow-lg"
        >
          {options.map((option) => (
            <li key={String(option.value)} role="none">
              <button
                type="button"
                role="menuitemradio"
                aria-checked={option.value === current}
                tabIndex={-1}
                onClick={() => {
                  onSelect(option.value);
                  setMenu(false);
                  button.current?.focus();
                }}
                className="flex min-h-11 w-full items-center gap-2 px-3 text-start hover:bg-on-video/15 focus-visible:bg-on-video/20 focus-visible:outline-none aria-checked:font-semibold"
              >
                <span aria-hidden="true" className="w-4">
                  {option.value === current ? "✓" : ""}
                </span>
                {option.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
