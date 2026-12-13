import type { HTMLAttributes } from "react";
import { cn } from "./cn";

// Popover panel on the HTML `popover` attribute (slice 016a R2): light dismiss, Escape and top-layer stacking come
// from the browser; a button with `popoverTarget` opens it without script. Placement is the caller's (className).

export function popoverClasses(className = "") {
  return cn("m-0 min-w-56 rounded-lg border border-border bg-surface p-2 text-text shadow-lg", className);
}

export function Popover({ id, className, ...props }: HTMLAttributes<HTMLDivElement> & { id: string }) {
  return <div id={id} popover="auto" className={popoverClasses(className)} {...props} />;
}

/** One row of a popover menu (a link or button styled as a 44 px row). */
export function menuItemClasses(className = "") {
  return cn(
    "flex min-h-11 w-full items-center gap-3 rounded-md px-3 text-start text-base font-medium text-text hover:bg-surface-2",
    className,
  );
}
