import type { ReactNode } from "react";
import { cn } from "./cn";

/** A designed empty list: line drawing, title, one sentence and a next step (slice 016a FR-015). */
export function EmptyState({
  art,
  title,
  body,
  action,
  level = 2,
  className,
}: {
  art: ReactNode;
  title: ReactNode;
  body?: ReactNode;
  action?: ReactNode;
  level?: 2 | 3;
  className?: string;
}) {
  const Heading = `h${level}` as const;
  return (
    <div
      className={cn(
        "flex flex-col items-center gap-3 rounded-lg border border-dashed border-border bg-surface px-6 py-10 text-center",
        className,
      )}
    >
      {art}
      <Heading className="text-xl font-semibold text-text">{title}</Heading>
      {body ? <p className="max-w-md text-muted">{body}</p> : null}
      {action ? <div className="mt-2 flex flex-wrap justify-center gap-3">{action}</div> : null}
    </div>
  );
}
