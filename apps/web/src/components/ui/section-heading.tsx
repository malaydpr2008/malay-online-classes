import type { ReactNode } from "react";
import { cn } from "./cn";

/** The one section header of pages and blocks: optional eyebrow, title, description and an action on the right. */
export function SectionHeading({
  title,
  eyebrow,
  description,
  action,
  level = 2,
  id,
  align = "start",
  className,
}: {
  title: ReactNode;
  eyebrow?: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  level?: 1 | 2 | 3;
  id?: string;
  align?: "start" | "center";
  className?: string;
}) {
  const Heading = `h${level}` as const;
  const size = level === 1 ? "text-4xl md:text-5xl" : level === 2 ? "text-2xl md:text-3xl" : "text-xl md:text-2xl";
  return (
    <div
      className={cn(
        "flex gap-x-6 gap-y-3",
        // one alignment set per case: cn() doesn't resolve conflicting utilities (research R1)
        align === "center" ? "flex-col items-center text-center" : "flex-wrap items-end justify-between",
        className,
      )}
    >
      <div className={cn("flex max-w-3xl flex-col gap-2", align === "center" && "items-center")}>
        {eyebrow ? <p className="text-sm font-semibold tracking-wide text-muted uppercase">{eyebrow}</p> : null}
        <Heading id={id} className={cn("font-heading tracking-heading text-text", size)}>
          {title}
        </Heading>
        {description ? <p className="text-lg text-muted">{description}</p> : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  );
}
