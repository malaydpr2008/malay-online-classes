"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";

/**
 * Applies catalog filters as soon as a checkbox or the sort changes (the forms work without it via
 * their Apply button; research R6). Route-local: only the catalog and subject pages load it.
 */
export function CatalogFilters({ formSelector }: { formSelector: string }) {
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    const forms = [...document.querySelectorAll<HTMLFormElement>(formSelector)];
    function onChange(event: Event) {
      const form = event.currentTarget as HTMLFormElement;
      const query = new URLSearchParams();
      for (const [key, value] of new FormData(form)) {
        if (typeof value === "string" && value && !(key === "sort" && value === "recommended")) {
          query.append(key, value);
        }
      }
      const search = query.toString();
      router.replace(search ? `${pathname}?${search}` : pathname, { scroll: false });
    }
    forms.forEach((form) => form.addEventListener("change", onChange));
    return () => forms.forEach((form) => form.removeEventListener("change", onChange));
  }, [formSelector, pathname, router]);

  return null;
}
