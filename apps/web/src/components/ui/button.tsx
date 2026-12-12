import type { ButtonHTMLAttributes } from "react";
import { cn } from "./cn";

// The kit's button (slice 016a, contracts/ui-kit.md). shadcn/ui's API on our tokens, with no dependency:
// the shell's client components import it, so whatever it imports lands on every page (research R1).
const base =
  "ui-button inline-flex items-center justify-center gap-2 rounded-md text-center font-semibold leading-tight " +
  "transition-[background-color,border-color,color,box-shadow] duration-[var(--duration-fast)] " +
  "ease-[var(--ease-standard)] select-none disabled:pointer-events-none disabled:opacity-50 " +
  "aria-disabled:pointer-events-none aria-disabled:opacity-50";

const variants = {
  primary: "bg-primary text-on-primary shadow-xs hover:bg-primary/90",
  accent: "bg-accent text-on-accent shadow-xs hover:bg-accent/90",
  outline:
    "border border-border bg-surface text-text shadow-xs hover:border-border-strong hover:bg-surface-2 " +
    "aria-pressed:border-accent aria-pressed:bg-accent-soft",
  // on the always-dark video band (lesson and masterclass player chrome)
  onVideo: "border border-on-video/70 text-on-video hover:bg-on-video/10 aria-pressed:bg-on-video/15",
  ghost: "text-text hover:bg-surface-2",
  link: "text-text underline decoration-accent decoration-2 underline-offset-4 hover:decoration-text",
  danger: "bg-danger text-on-primary shadow-xs hover:bg-danger/90",
} as const;

const sizes = {
  sm: "min-h-9 px-3 py-1.5 text-sm",
  md: "min-h-11 px-5 py-2 text-base", // 026a: 16 px letters for older eyes on phones
  lg: "min-h-12 px-6 py-2.5 text-base",
  icon: "size-11 shrink-0 p-0",
} as const;

// a link-styled button keeps the tap height but no side padding
const linkSizes = {
  sm: "min-h-9 text-sm",
  md: "min-h-11 text-base",
  lg: "min-h-12 text-base",
  icon: "size-11",
} as const;

export type ButtonVariant = keyof typeof variants;
export type ButtonSize = keyof typeof sizes;

export function buttonClasses({
  variant = "accent",
  size = "md",
  className = "",
}: { variant?: ButtonVariant; size?: ButtonSize; className?: string } = {}): string {
  return cn(base, variants[variant], variant === "link" ? linkSizes[size] : sizes[size], className);
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** Shows a spinner, sets aria-busy and disables the button. */
  loading?: boolean;
  /** Accessible name for an icon-only button (size "icon"). */
  label?: string;
};

export function Button({
  variant,
  size,
  className,
  type = "button",
  loading = false,
  label,
  disabled,
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={buttonClasses({ variant, size, className })}
      aria-label={label ?? props["aria-label"]}
      aria-busy={loading || undefined}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? <Spinner /> : null}
      {children}
    </button>
  );
}

/** A small spinning ring in the current text colour (no animation under reduced motion: global rule). */
export function Spinner({ className }: { className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        "inline-block size-4 animate-spin rounded-full border-2 border-current border-r-transparent",
        className,
      )}
    />
  );
}
