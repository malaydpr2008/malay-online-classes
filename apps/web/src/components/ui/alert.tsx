import type { ReactNode } from "react";
import { cn } from "./cn";

// Notices (slice 016a). Danger alerts interrupt screen readers (role="alert"); the others are polite.
const variants = {
  info: { box: "border-info/40 bg-info-soft", icon: "text-info" },
  success: { box: "border-success/40 bg-success-soft", icon: "text-success" },
  warning: { box: "border-warning/40 bg-warning-soft", icon: "text-warning" },
  danger: { box: "border-danger/40 bg-danger-soft", icon: "text-danger" },
} as const;

export type AlertVariant = keyof typeof variants;

export function Alert({
  variant = "info",
  title,
  icon,
  action,
  className,
  children,
  id,
}: {
  variant?: AlertVariant;
  title?: ReactNode;
  icon?: ReactNode;
  action?: ReactNode;
  className?: string;
  children?: ReactNode;
  id?: string;
}) {
  const style = variants[variant];
  return (
    <div
      id={id}
      role={variant === "danger" ? "alert" : "status"}
      className={cn("flex gap-3 rounded-lg border p-4 text-sm text-text", style.box, className)}
    >
      {icon ? (
        <span aria-hidden="true" className={cn("mt-0.5 shrink-0 [&>svg]:size-5", style.icon)}>
          {icon}
        </span>
      ) : null}
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        {title ? <p className="font-semibold">{title}</p> : null}
        {children ? <div className="text-text [&_a]:font-semibold [&_a]:underline">{children}</div> : null}
        {action ? <div className="mt-2 flex flex-wrap gap-2">{action}</div> : null}
      </div>
    </div>
  );
}
