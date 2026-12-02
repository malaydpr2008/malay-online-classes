import type { DialogHTMLAttributes, ReactNode, Ref } from "react";
import { cn } from "./cn";

// Dialog markup on the native <dialog> element (slice 016a R2): focus trapping, Escape and the backdrop come from the
// browser. Opening stays with each owner (search, report, the phone Menu, the gallery); the close button is a
// `method="dialog"` form, so closing works without any script.

const variants = {
  center:
    "m-auto w-[min(32rem,calc(100vw-2rem))] max-h-[85dvh] rounded-xl border border-border bg-surface p-0 text-text " +
    "shadow-lg backdrop:bg-overlay/60",
  sheet:
    "m-0 mt-auto max-h-[85dvh] w-full max-w-none rounded-t-xl border border-border bg-surface p-0 text-text " +
    "shadow-lg backdrop:bg-overlay/60 md:m-auto md:w-[min(32rem,calc(100vw-2rem))] md:rounded-xl",
} as const;

export type DialogVariant = keyof typeof variants;

export function dialogClasses({
  variant = "center",
  className = "",
}: { variant?: DialogVariant; className?: string } = {}) {
  return cn(variants[variant], className);
}

export function Dialog({
  variant,
  className,
  ref,
  ...props
}: DialogHTMLAttributes<HTMLDialogElement> & { variant?: DialogVariant; ref?: Ref<HTMLDialogElement> }) {
  return <dialog ref={ref} className={dialogClasses({ variant, className })} {...props} />;
}

export function DialogHeader({
  title,
  titleId,
  closeLabel,
  description,
}: {
  title: ReactNode;
  titleId: string;
  /** Accessible name of the close button; omit to render no close button. */
  closeLabel?: string;
  description?: ReactNode;
}) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-border px-5 py-4">
      <div className="flex flex-col gap-1">
        <h2 id={titleId} className="text-lg font-semibold text-text">
          {title}
        </h2>
        {description ? <p className="text-sm text-muted">{description}</p> : null}
      </div>
      {closeLabel ? (
        <form method="dialog">
          <button
            type="submit"
            aria-label={closeLabel}
            className="-me-2 -mt-1 grid size-11 shrink-0 place-items-center rounded-md text-muted hover:bg-surface-2 hover:text-text"
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 16 16"
              className="size-4"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.75"
              strokeLinecap="round"
            >
              <path d="m4 4 8 8M12 4l-8 8" />
            </svg>
          </button>
        </form>
      ) : null}
    </div>
  );
}

export function DialogBody({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn("overflow-y-auto px-5 py-4", className)}>{children}</div>;
}

export function DialogFooter({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={cn("flex flex-wrap justify-end gap-3 border-t border-border bg-surface-2 px-5 py-4", className)}>
      {children}
    </div>
  );
}
