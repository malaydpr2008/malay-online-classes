"use client";

import { useTranslations } from "next-intl";
import { PRIMARY_NAV, isActivePath } from "@/config/nav";
import { Link, usePathname } from "@/i18n/navigation";

export function NavLinks({
  variant = "header",
  onNavigate,
}: {
  variant?: "header" | "sheet";
  onNavigate?: () => void;
}) {
  const t = useTranslations("nav");
  const pathname = usePathname();
  const isSheet = variant === "sheet";

  return (
    <ul className={isSheet ? "flex flex-col gap-1" : "flex items-center gap-1"}>
      {PRIMARY_NAV.map((item) => {
        const active = isActivePath(pathname, item.href);
        return (
          <li key={item.href}>
            <Link
              href={item.href}
              aria-current={active ? "page" : undefined}
              onClick={onNavigate}
              className={[
                "flex min-h-11 items-center rounded-md px-3 font-medium transition-colors duration-[var(--duration-fast)]",
                isSheet ? "text-lg" : "text-sm",
                active ? "bg-surface-2 text-text" : "text-muted hover:bg-surface-2 hover:text-text",
              ].join(" ")}
            >
              {t(item.labelKey)}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}
