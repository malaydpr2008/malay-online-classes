// Built-in primary navigation (header + menu sheet), used only without a CMS menu. Labels are message keys
// under `nav.*`. No `/institute`: a static list can't know whether that page is live (016 research R6); the
// CMS menu links it with the page chooser, so it hides itself while the page is a draft.
export const PRIMARY_NAV = [
  { href: "/courses", labelKey: "courses" },
  { href: "/answers", labelKey: "answers" },
  { href: "/donate", labelKey: "donate" },
] as const;

/** A navigation link as the CMS delivers it (internal paths have no locale prefix). */
export type NavItem = { label: string; href: string; external: boolean };

export function isActivePath(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

// The phone Menu leads with these (016 research R6); the header keeps the CMS menu order.
const MENU_FIRST = ["/institute", "/donate"];

/** Menu order: Shreeji Tutorials, then Donate, then the rest as the CMS lists them. Pure; runs on the server. */
export function menuOrder(items: NavItem[]): NavItem[] {
  const first = MENU_FIRST.flatMap((href) => items.filter((item) => item.href === href));
  return [...first, ...items.filter((item) => !MENU_FIRST.includes(item.href))];
}
