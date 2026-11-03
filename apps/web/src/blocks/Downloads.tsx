import { ResourceList } from "@/components/courses/ResourceList";
import type { BlockProps } from "./types";

/** #22 Download / resource list — the API already dropped documents of unpublished content. */
export function Downloads({ value }: BlockProps<"downloads">) {
  if (!value.items.length) return null;
  return (
    <div>
      {value.heading && <h2 className="mb-4 text-2xl font-bold text-text">{value.heading}</h2>}
      <ResourceList items={value.items} />
    </div>
  );
}
