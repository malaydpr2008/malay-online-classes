import { Skeleton } from "@/components/ui/skeleton";

/**
 * The discussion keeps one shape from first paint to loaded (016a follow-up): the loader, the loading state and
 * the loaded state share these slots, so a signed-out visitor on a discussion with no comments or a short one
 * sees nothing move. The body reserves the drawn empty state's height; longer discussions still grow.
 */
export const ACTION_SLOT = "mt-4 min-h-11";
export const BODY_SLOT = "mt-6 min-h-60";

export function DiscussionSkeleton() {
  return (
    <ul aria-hidden="true" className="space-y-6">
      {[0, 1, 2].map((i) => (
        <li key={i} className="flex gap-3">
          <Skeleton shape="circle" className="size-8" />
          <span className="flex flex-1 flex-col gap-2">
            <Skeleton className="w-40" />
            <Skeleton className={i === 1 ? "w-2/3" : "w-full"} />
          </span>
        </li>
      ))}
    </ul>
  );
}
