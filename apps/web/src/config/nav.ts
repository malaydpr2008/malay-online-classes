// Built-in primary navigation (header + menu sheet), used only without a CMS menu. Labels are message keys
// under `nav.*`. No `/institute`: a static list can't know whether that page is live (016 research R6); the
// CMS menu links it with the page chooser, so it hides itself while the page is a draft.
export const PRIMARY_NAV = [
  { href: "/courses", labelKey: "courses" },
  { href: "/answers", labelKey: "answers" },
  { href: "/donate", labelKey: "donate" },
] as const;

/** A navigation link as the CMS delivers it (internal paths have no locale prefix). */
export type NavItem = { label: string; href: string; external: boolean; prefetch?: false };

export function isActivePath(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

/** Which sections have something public (site chrome, slice 026b). Missing = assume content. */
export type NavSections = { courses: boolean; paths: boolean; answers: boolean; blog: boolean };

export type NavGroupKey = "learn" | "read";

/** A header or Menu entry: a plain link, or a group of links with a panel (026b FR-001). */
export type NavEntry =
  { kind: "link"; item: NavItem } | { kind: "group"; key: NavGroupKey; label: string; items: NavItem[] };

// Groups are fixed in code; the CMS keeps choosing the links and their labels (026b FR-001).
const GROUP_OF: Record<string, NavGroupKey> = {
  "/courses": "learn",
  "/paths": "learn",
  "/answers": "learn",
  "/scriptures": "read",
  "/blog": "read",
};

// Sections that leave the menus while nothing in them is public; Courses always stays (FR-005).
const SECTION_OF: Record<string, keyof NavSections> = { "/paths": "paths", "/answers": "answers", "/blog": "blog" };

/**
 * Turns the CMS links into header entries: Learn and Read gather their links where the first of them stood,
 * Learning paths join Learn once one is published, empty sections drop out, a group left with one link is a
 * plain link. Pure; runs on the server.
 */
export function groupNav(
  items: NavItem[],
  sections: NavSections | null | undefined,
  labels: { learn: string; read: string; paths: string },
): NavEntry[] {
  const shown = (item: NavItem) => {
    const section = item.external ? undefined : SECTION_OF[item.href];
    return !section || !sections || sections[section];
  };
  const kept = items.filter(shown);
  if (sections?.paths && !kept.some((item) => item.href === "/paths")) {
    const at = kept.findIndex((item) => item.href === "/courses");
    const paths = { label: labels.paths, href: "/paths", external: false };
    if (at >= 0) kept.splice(at + 1, 0, paths);
  }
  const groups = new Map<NavGroupKey, NavItem[]>();
  for (const item of kept) {
    const key = item.external ? undefined : GROUP_OF[item.href];
    if (key) groups.set(key, [...(groups.get(key) ?? []), item]);
  }
  const entries: NavEntry[] = [];
  const placed = new Set<NavGroupKey>();
  for (const item of kept) {
    const key = item.external ? undefined : GROUP_OF[item.href];
    if (!key) {
      entries.push({ kind: "link", item });
      continue;
    }
    if (placed.has(key)) continue;
    placed.add(key);
    const members = groups.get(key) ?? [];
    const [only] = members;
    entries.push(
      members.length === 1 && only
        ? { kind: "link", item: only }
        : { kind: "group", key, label: labels[key], items: members },
    );
  }
  return entries;
}

/** True when the page is inside one of the entry's links (a group is current when any member is). */
export function entryActive(pathname: string, entry: NavEntry): boolean {
  const items = entry.kind === "link" ? [entry.item] : entry.items;
  return items.some((item) => !item.external && isActivePath(pathname, item.href));
}

export type MenuSectionKey = NavGroupKey | "institute" | "support" | "more";

/** A headed list in the phone Menu (026b FR-003). */
export type MenuSection = { key: MenuSectionKey; items: NavItem[] };

const MENU_ORDER: MenuSectionKey[] = ["learn", "read", "institute", "support", "more"];

/** The phone Menu's headed lists: Learn, Read, Shreeji Tutorials, Support us, then any other link. Pure. */
export function menuSections(entries: NavEntry[]): MenuSection[] {
  const by = new Map<MenuSectionKey, NavItem[]>();
  const add = (key: MenuSectionKey, items: NavItem[]) => by.set(key, [...(by.get(key) ?? []), ...items]);
  for (const entry of entries) {
    if (entry.kind === "group") {
      add(entry.key, entry.items);
      continue;
    }
    const { item } = entry;
    const group = item.external ? undefined : GROUP_OF[item.href];
    const key: MenuSectionKey = group
      ? group
      : item.href === "/institute"
        ? "institute"
        : item.href === "/donate"
          ? "support"
          : "more";
    add(key, [item]);
  }
  // every section in order, empty ones too: the Menu adds the signed-in links, then leaves out what stays empty
  return MENU_ORDER.map((key) => ({ key, items: by.get(key) ?? [] }));
}
