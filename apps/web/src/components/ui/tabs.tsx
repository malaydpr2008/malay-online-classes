import type { ReactNode } from "react";
import { cn } from "./cn";

// Tabs (slice 016a): server markup that the shell script upgrades to WAI-ARIA tabs (`data-enhance="tabs"`,
// components/shell/enhance-script.ts). Without JavaScript every panel shows, one after another, with its heading.

const listVariants = {
  underline: "flex flex-wrap gap-1 border-b border-border",
  pill: "inline-flex flex-wrap gap-1 rounded-lg bg-surface-2 p-1",
} as const;

const tabVariants = {
  underline:
    "-mb-px min-h-11 border-b-2 border-transparent px-4 py-2 font-semibold text-muted transition-colors " +
    "hover:text-text aria-selected:border-accent aria-selected:text-text",
  pill:
    "min-h-10 rounded-md px-4 py-2 text-sm font-semibold text-muted transition-colors hover:text-text " +
    "aria-selected:bg-surface aria-selected:text-text aria-selected:shadow-xs",
} as const;

export type TabsVariant = keyof typeof listVariants;

export type TabItem = { title: ReactNode; content: ReactNode };

export function Tabs({
  id,
  label,
  items,
  variant = "underline",
  headingLevel = 3,
  className,
}: {
  /** Unique, stable DOM id prefix. */
  id: string;
  /** Accessible name of the tab list. */
  label: string;
  items: TabItem[];
  variant?: TabsVariant;
  headingLevel?: 2 | 3 | 4;
  className?: string;
}) {
  const Heading = `h${headingLevel}` as const;
  return (
    <div id={id} data-enhance="tabs" data-tab-count={items.length} className={className}>
      <div
        data-tablist=""
        hidden
        suppressHydrationWarning
        aria-label={label}
        className={cn("mb-6", listVariants[variant])}
      >
        {items.map((item, i) => (
          <button
            key={i}
            type="button"
            data-tab={`${id}-${i}`}
            suppressHydrationWarning
            className={tabVariants[variant]}
          >
            {item.title}
          </button>
        ))}
      </div>
      <div className="space-y-8">
        {items.map((item, i) => (
          <section key={i} id={`${id}-${i}`} data-tab-panel="" suppressHydrationWarning className="space-y-4">
            <Heading data-tab-title="" suppressHydrationWarning className="text-xl font-semibold text-text">
              {item.title}
            </Heading>
            {item.content}
          </section>
        ))}
      </div>
    </div>
  );
}
