"use client";

import { isActivePath, type NavItem } from "@/config/nav";
import { Link, usePathname } from "@/i18n/navigation";

/** Primary navigation links; the items come from the CMS (or the built-in fallback) via SiteShell. */
export function NavLinks({
  items,
  variant = "header",
  onNavigate,
}: {
  items: NavItem[];
  variant?: "header" | "sheet";
  onNavigate?: () => void;
}) {
  const pathname = usePathname();
  const isSheet = variant === "sheet";

  return (
    <ul className={isSheet ? "flex flex-col gap-1" : "flex items-center gap-1"}>
      {items.map((item) => {
        const active = !item.external && isActivePath(pathname, item.href);
        const LinkTag = item.external ? "a" : Link;
        return (
          <li key={item.href}>
            <LinkTag
              href={item.href}
              {...(item.prefetch === false && !item.external ? { prefetch: false } : {})}
              aria-current={active ? "page" : undefined}
              onClick={onNavigate}
              className={[
                "flex min-h-11 items-center rounded-md px-3 font-medium transition-colors duration-[var(--duration-fast)]",
                isSheet ? "text-lg" : "text-base",
                active ? "bg-surface-2 text-text" : "text-muted hover:bg-surface-2 hover:text-text",
              ].join(" ")}
            >
              {item.label}
            </LinkTag>
          </li>
        );
      })}
    </ul>
  );
}
