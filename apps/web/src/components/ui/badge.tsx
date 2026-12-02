import type { HTMLAttributes } from "react";
import { cn } from "./cn";

// Badges (slice 016a): status text on its soft background, AA-checked in tokens-contrast.test.ts.
const variants = {
  neutral: "bg-surface-2 text-text",
  accent: "bg-accent-soft text-text",
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
  danger: "bg-danger-soft text-danger",
  info: "bg-info-soft text-info",
  outline: "border border-border text-muted",
} as const;

export type BadgeVariant = keyof typeof variants;

export function badgeClasses({
  variant = "neutral",
  className = "",
}: { variant?: BadgeVariant; className?: string } = {}) {
  return cn(
    "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap",
    variants[variant],
    className,
  );
}

export function Badge({ variant, className, ...props }: HTMLAttributes<HTMLSpanElement> & { variant?: BadgeVariant }) {
  return <span data-ui="badge" className={badgeClasses({ variant, className })} {...props} />;
}
