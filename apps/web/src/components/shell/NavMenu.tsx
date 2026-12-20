"use client";

import { useState } from "react";
import { entryActive, isActivePath, type NavEntry, type NavItem } from "@/config/nav";
import { Link, usePathname } from "@/i18n/navigation";

export type NavMenuClasses = { panel: string; item: string };

const topClass =
  "flex min-h-11 items-center gap-1 rounded-md px-3 text-base font-medium whitespace-nowrap transition-colors duration-[var(--duration-fast)]";

function tone(active: boolean) {
  return active ? "bg-surface-2 text-text" : "text-muted hover:bg-surface-2 hover:text-text";
}

function NavAnchor({ item, className, onClick }: { item: NavItem; className: string; onClick?: () => void }) {
  const pathname = usePathname();
  const active = !item.external && isActivePath(pathname, item.href);
  const props = { "aria-current": active ? ("page" as const) : undefined, className, onClick };
  return item.external ? (
    <a href={item.href} {...props}>
      {item.label}
    </a>
  ) : (
    <Link href={item.href} {...props}>
      {item.label}
    </Link>
  );
}

/**
 * The header's primary navigation in groups (slice 026b): a group is a disclosure button with a native
 * `popover` panel of plain links (WAI disclosure navigation, research R4). The browser opens it by click, Enter or
 * Space, closes it by Esc or a click outside and returns focus to the button; choosing a link closes it here.
 * Kit classes arrive as strings from the server Header (016a).
 */
export function NavMenu({ entries, classes }: { entries: NavEntry[]; classes: NavMenuClasses }) {
  const pathname = usePathname();
  const [open, setOpen] = useState<string | null>(null);
  return (
    <ul className="flex items-center gap-1">
      {entries.map((entry) => {
        const active = entryActive(pathname, entry);
        if (entry.kind === "link") {
          return (
            <li key={entry.item.href}>
              <NavAnchor item={entry.item} className={`${topClass} ${tone(active)}`} />
            </li>
          );
        }
        const id = `nav-${entry.key}`;
        return (
          <li key={entry.key}>
            <button
              type="button"
              popoverTarget={id}
              // the browser keeps the open state; screen readers and the chevron read it from here (FR-002)
              aria-expanded={open === id}
              data-nav-group={entry.key}
              className={`${topClass} ${tone(active || open === id)} [&[aria-expanded=true]>span]:-rotate-135`}
            >
              {entry.label}
              {/* a CSS chevron: an icon import would cost every page ~250 B (home JS budget) */}
              <span
                aria-hidden="true"
                className="ms-1 mb-1 size-2 rotate-45 border-e-2 border-b-2 border-current transition-transform"
              />
            </button>
            <div
              id={id}
              popover="auto"
              className={classes.panel}
              onToggle={(event) => {
                const next = (event.nativeEvent as ToggleEvent).newState === "open";
                setOpen((current) => (next ? id : current === id ? null : current));
              }}
            >
              <ul className="flex flex-col gap-0.5">
                {entry.items.map((item) => (
                  <li key={item.href}>
                    <NavAnchor
                      item={item}
                      className={classes.item}
                      onClick={() => document.getElementById(id)?.hidePopover?.()}
                    />
                  </li>
                ))}
              </ul>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
