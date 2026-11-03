"use client";

import { useEffect } from "react";

/**
 * Marks the table-of-contents link of the section being read (`aria-current="location"`).
 * Renders nothing; the TOC links work without it (US2-8). Route-local to the lesson reader.
 */
export function TocHighlighter({ navId, headingIds }: { navId: string; headingIds: string[] }) {
  useEffect(() => {
    const nav = document.getElementById(navId);
    const headings = headingIds
      .map((id) => document.getElementById(id))
      .filter((element): element is HTMLElement => element !== null);
    if (!nav || !headings.length || !("IntersectionObserver" in window)) return;

    const visible = new Set<string>();
    function mark() {
      const current = headingIds.find((id) => visible.has(id)) ?? null;
      nav?.querySelectorAll<HTMLAnchorElement>("a[href^='#']").forEach((link) => {
        if (current && link.hash === `#${current}`) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    }
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) visible.add(entry.target.id);
          else visible.delete(entry.target.id);
        }
        mark();
      },
      { rootMargin: "0px 0px -70% 0px" },
    );
    headings.forEach((heading) => observer.observe(heading));
    return () => observer.disconnect();
  }, [navId, headingIds]);
  return null;
}
