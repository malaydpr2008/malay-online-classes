import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

// Cards (slice 016a, contracts/ui-kit.md): 16 px radius, soft layered shadow, one look everywhere.
const variants = {
  default: "border border-border bg-surface shadow-sm",
  interactive:
    "border border-border bg-surface shadow-sm transition-[box-shadow,border-color] duration-[var(--duration-base)] " +
    "ease-[var(--ease-standard)] hover:border-border-strong hover:shadow-card-hover focus-within:shadow-card-hover",
  muted: "bg-surface-2",
  // editor card styles on grid blocks (slice 018a): "elevated" is `default`
  outlined: "border border-border bg-surface",
  plain: "bg-transparent",
} as const;

export type CardVariant = keyof typeof variants;

export function cardClasses({
  variant = "default",
  className = "",
}: { variant?: CardVariant; className?: string } = {}) {
  // the look only: layout (flex, grid, padding) is the caller's, so classes never conflict (cn() doesn't merge)
  return cn("relative rounded-lg text-text", variants[variant], className);
}

type As = "div" | "article" | "li" | "section" | "aside";

export function Card({
  as: Tag = "div",
  variant,
  className,
  ...props
}: HTMLAttributes<HTMLElement> & { as?: As; variant?: CardVariant }) {
  return (
    <Tag data-ui="card" className={cardClasses({ variant, className: cn("flex flex-col", className) })} {...props} />
  );
}

export function CardHeader({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("flex flex-col gap-1.5 p-5 pb-0 sm:p-6 sm:pb-0", className)} {...props} />;
}

export function CardBody({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("flex flex-1 flex-col gap-3 p-5 sm:p-6", className)} {...props} />;
}

export function CardFooter({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("flex flex-wrap items-center gap-3 px-5 pb-5 sm:px-6 sm:pb-6", className)} {...props} />;
}

/** A 16:9 media box at the top of a card; its height is fixed by the ratio, so nothing shifts while images load. */
export function CardMedia({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={cn("relative aspect-video overflow-hidden rounded-t-lg bg-surface-2", className)}>{children}</div>
  );
}
