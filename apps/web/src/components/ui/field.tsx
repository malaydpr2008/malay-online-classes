import type { LabelHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

// A labelled form field (slice 016a, contracts/ui-kit.md). It wires id, aria-describedby and aria-invalid into the
// control through a render prop, so every form announces help and errors the same way.

export type ControlProps = {
  id: string;
  "aria-describedby"?: string;
  "aria-invalid"?: true;
  required?: boolean;
};

export function Field({
  id,
  label,
  help,
  error,
  required = false,
  marker,
  className,
  children,
}: {
  id: string;
  label: ReactNode;
  help?: ReactNode;
  error?: ReactNode;
  required?: boolean;
  /** "required" / "optional" text from the `ui` messages, shown after the label. */
  marker?: string;
  className?: string;
  children: (control: ControlProps) => ReactNode;
}) {
  const helpId = help ? `${id}-help` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [errorId, helpId].filter(Boolean).join(" ") || undefined;
  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <Label htmlFor={id}>
        {label}
        {marker ? <span className="ms-1.5 text-xs font-normal text-muted">{marker}</span> : null}
      </Label>
      {children({ id, "aria-describedby": describedBy, "aria-invalid": error ? true : undefined, required })}
      {error ? <ErrorText id={errorId!}>{error}</ErrorText> : null}
      {help ? <Help id={helpId!}>{help}</Help> : null}
    </div>
  );
}

export function Label({ className, ...props }: LabelHTMLAttributes<HTMLLabelElement>) {
  // eslint-disable-next-line jsx-a11y/label-has-associated-control -- callers pass htmlFor
  return <label data-ui="label" className={cn("text-sm font-semibold text-text", className)} {...props} />;
}

export function Help({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p id={id} className="text-sm text-muted">
      {children}
    </p>
  );
}

export function ErrorText({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p id={id} className="flex items-start gap-1.5 text-sm font-medium text-danger">
      <svg aria-hidden="true" viewBox="0 0 16 16" className="mt-0.5 size-4 shrink-0" fill="none" stroke="currentColor">
        <circle cx="8" cy="8" r="6.5" strokeWidth="1.5" />
        <path d="M8 4.5v4M8 11h.01" strokeWidth="1.75" strokeLinecap="round" />
      </svg>
      <span>{children}</span>
    </p>
  );
}
