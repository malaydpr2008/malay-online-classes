import type { CSSProperties } from "react";
import { cn } from "./cn";

const clamp = (value: number) => Math.min(100, Math.max(0, Math.round(value)));

/** A progress bar (emerald on a soft track). `label` is its accessible name. */
export function Progress({
  value,
  label,
  className,
  tone = "success",
}: {
  value: number;
  label: string;
  className?: string;
  tone?: "success" | "accent";
}) {
  const percent = clamp(value);
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuenow={percent}
      aria-valuemin={0}
      aria-valuemax={100}
      className={cn("h-2 w-full overflow-hidden rounded-full bg-surface-2", className)}
    >
      <div
        className={cn(
          "h-full rounded-full transition-[width] duration-[var(--duration-slow)]",
          tone === "success" ? "bg-success" : "bg-accent",
        )}
        style={{ width: `${percent}%` }}
      />
    </div>
  );
}

/**
 * The circular progress mark of course cards. Same `.progress-ring` look the shell script draws for signed-in
 * Learners (globals.css), so server- and script-drawn rings match. Positioned by its parent.
 */
export function ProgressRing({ value, label, className }: { value: number; label: string; className?: string }) {
  return (
    <span
      role="img"
      aria-label={label}
      className={cn("progress-ring", className)}
      style={{ "--progress": `${clamp(value)}%` } as CSSProperties}
    />
  );
}
