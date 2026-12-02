import type { HTMLAttributes, ReactNode, TdHTMLAttributes, ThHTMLAttributes } from "react";
import { cn } from "./cn";

// Tables (slice 016a): a bordered, horizontally scrollable wrapper (keyboard-focusable so it can be scrolled
// without a mouse) and a caption for screen readers.

export function Table({
  caption,
  captionHidden = false,
  variant = "default",
  className,
  children,
}: {
  caption: ReactNode;
  captionHidden?: boolean;
  variant?: "default" | "compact";
  className?: string;
  children: ReactNode;
}) {
  return (
    // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- scrollable region must be reachable by keyboard
    <div tabIndex={0} className={cn("overflow-x-auto rounded-lg border border-border bg-surface", className)}>
      <table
        data-density={variant}
        className={cn(
          "w-full border-collapse text-start text-sm text-text",
          variant === "compact"
            ? "[&_td]:px-3 [&_td]:py-2 [&_th]:px-3 [&_th]:py-2"
            : "[&_td]:px-4 [&_td]:py-3 [&_th]:px-4 [&_th]:py-3",
        )}
      >
        <caption className={captionHidden ? "sr-only" : "px-4 pt-3 text-start text-sm font-semibold text-muted"}>
          {caption}
        </caption>
        {children}
      </table>
    </div>
  );
}

export function TableHead({ className, ...props }: HTMLAttributes<HTMLTableSectionElement>) {
  return <thead className={cn("bg-surface-2 text-start", className)} {...props} />;
}

export function TableRow({ className, ...props }: HTMLAttributes<HTMLTableRowElement>) {
  return <tr className={cn("border-b border-border last:border-0", className)} {...props} />;
}

export function TableHeaderCell({ className, scope = "col", ...props }: ThHTMLAttributes<HTMLTableCellElement>) {
  return (
    <th scope={scope} className={cn("text-start font-semibold whitespace-nowrap text-text", className)} {...props} />
  );
}

export function TableCell({ className, ...props }: TdHTMLAttributes<HTMLTableCellElement>) {
  return <td className={cn("align-top", className)} {...props} />;
}
