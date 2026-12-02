import { cn } from "./cn";

// Loading placeholders (slice 016a R12). Hidden from screen readers; the list around them sets aria-busy.
// Give them the size of the content they stand for, so nothing moves when it arrives (CLS).

const shapes = {
  text: "h-4 w-full rounded-sm",
  block: "h-24 w-full rounded-md",
  circle: "size-10 rounded-full",
} as const;

export function Skeleton({ shape = "text", className }: { shape?: keyof typeof shapes; className?: string }) {
  return <span aria-hidden="true" className={cn("ui-skeleton block", shapes[shape], className)} />;
}

/** A card-sized placeholder: 16:9 media, a title and a meta line. */
export function SkeletonCard({ className }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={cn("flex flex-col overflow-hidden rounded-lg border border-border bg-surface", className)}
    >
      <span className="ui-skeleton block aspect-video w-full" />
      <div className="flex flex-col gap-3 p-5">
        <span className="ui-skeleton block h-5 w-4/5 rounded-sm" />
        <span className="ui-skeleton block h-4 w-2/5 rounded-sm" />
      </div>
    </div>
  );
}
