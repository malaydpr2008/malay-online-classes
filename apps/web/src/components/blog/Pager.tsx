import { ChevronLeft, ChevronRight } from "lucide-react";
import { useTranslations } from "next-intl";
import { cn } from "@/components/ui/cn";
import { Link } from "@/i18n/navigation";
import { listPath } from "@/lib/blog";

const NEAR = 2;

/** Page numbers to show: first, last, and the current page ±2; `null` marks a gap of two or more. */
export function pageItems(page: number, pages: number): (number | null)[] {
  const shown = [1, ...Array.from({ length: 2 * NEAR + 1 }, (_, i) => page - NEAR + i), pages];
  const numbers = [...new Set(shown)].filter((n) => n >= 1 && n <= pages).sort((a, b) => a - b);
  const items: (number | null)[] = [];
  for (const n of numbers) {
    const previous = items.length ? (items[items.length - 1] as number) : 0;
    // a gap of one page shows that page instead
    if (n - previous === 2) items.push(n - 1);
    else if (n - previous > 2) items.push(null);
    items.push(n);
  }
  return items;
}

const ITEM = "inline-flex min-h-11 min-w-11 items-center justify-center rounded-md px-3 text-sm font-medium";

/**
 * Numbered pages for blog lists (contracts/web.md): plain links, no JavaScript, no infinite scroll.
 * Page 1 is the list's own path (`/blog`), later pages `/blog/page/N`.
 */
export function Pager({ base, page, pages }: { base: string; page: number; pages: number }) {
  const t = useTranslations("blog.pager");
  if (pages <= 1) return null;
  return (
    <nav aria-label={t("label")} className="mt-10">
      <ul className="flex flex-wrap items-center justify-center gap-1">
        {page > 1 && (
          <li>
            <Link
              href={listPath(base, page - 1)}
              rel="prev"
              prefetch={false}
              className={cn(ITEM, "gap-1 text-text hover:bg-surface-2")}
            >
              <ChevronLeft aria-hidden="true" className="size-4 rtl:rotate-180" />
              {t("previous")}
            </Link>
          </li>
        )}
        {pageItems(page, pages).map((n, index) =>
          n === null ? (
            <li key={`gap-${index}`} aria-hidden="true" className={cn(ITEM, "text-muted")}>
              …
            </li>
          ) : (
            <li key={n}>
              <Link
                href={listPath(base, n)}
                prefetch={false}
                aria-current={n === page ? "page" : undefined}
                aria-label={t("page", { n })}
                className={cn(ITEM, n === page ? "bg-accent text-on-accent" : "text-text hover:bg-surface-2")}
              >
                {n}
              </Link>
            </li>
          ),
        )}
        {page < pages && (
          <li>
            <Link
              href={listPath(base, page + 1)}
              rel="next"
              prefetch={false}
              className={cn(ITEM, "gap-1 text-text hover:bg-surface-2")}
            >
              {t("next")}
              <ChevronRight aria-hidden="true" className="size-4 rtl:rotate-180" />
            </Link>
          </li>
        )}
      </ul>
    </nav>
  );
}
