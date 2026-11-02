// Primary navigation (header + menu sheet). Labels are message keys under `nav.*`.
export const PRIMARY_NAV = [
  { href: "/courses", labelKey: "courses" },
  { href: "/answers", labelKey: "answers" },
  { href: "/institute", labelKey: "institute" },
  { href: "/donate", labelKey: "donate" },
] as const;

export function isActivePath(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}
