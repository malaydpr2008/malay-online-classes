import type { InputHTMLAttributes, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { cn } from "./cn";

// Text controls (slice 016a): native elements, 44 px minimum height, a 3:1 border (WCAG 1.4.11) and an
// invalid style driven by aria-invalid, so the Field's wiring is also the styling.
const control =
  "block w-full rounded-md border border-border-strong bg-surface text-base text-text shadow-xs " +
  "placeholder:text-muted transition-[border-color,box-shadow] duration-[var(--duration-fast)] " +
  "hover:border-text/60 aria-[invalid=true]:border-danger disabled:cursor-not-allowed disabled:opacity-60";

const sizes = { md: "min-h-11 px-3.5 py-2", lg: "min-h-12 px-4 py-2.5 text-lg" } as const;
export type ControlSize = keyof typeof sizes;

export function controlClasses({ size = "md", className = "" }: { size?: ControlSize; className?: string } = {}) {
  return cn(control, sizes[size], className);
}

export function Input({
  controlSize,
  className,
  type = "text",
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { controlSize?: ControlSize }) {
  return (
    <input data-ui="control" type={type} className={controlClasses({ size: controlSize, className })} {...props} />
  );
}

export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      data-ui="control"
      className={cn(control, "min-h-28 px-3.5 py-2.5 leading-relaxed", className)}
      {...props}
    />
  );
}

export function Select({
  controlSize,
  className,
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement> & { controlSize?: ControlSize }) {
  return (
    <span className={cn("relative block", className)}>
      <select
        data-ui="control"
        className={controlClasses({ size: controlSize, className: "appearance-none pe-10" })}
        {...props}
      >
        {children}
      </select>
      <svg
        aria-hidden="true"
        viewBox="0 0 16 16"
        className="pointer-events-none absolute inset-y-0 end-3.5 my-auto size-4 text-muted"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="m4 6 4 4 4-4" />
      </svg>
    </span>
  );
}
