import { ResourceList } from "@/components/courses/ResourceList";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";

/** #22 Download / resource list — the API already dropped documents of unpublished content. */
export function Downloads({ value }: BlockProps<"downloads">) {
  if (!value.items.length) return null;
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} level={3} className="mb-4" />}
      <ResourceList items={value.items} />
    </div>
  );
}
