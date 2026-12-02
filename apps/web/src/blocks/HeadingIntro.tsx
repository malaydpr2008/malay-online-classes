import { SectionHeading } from "@/components/ui/section-heading";
import type { BlockProps } from "./types";

/** #3 Heading + intro — section starter, on the kit's section heading (016a). */
export function HeadingIntro({ value }: BlockProps<"heading">) {
  return (
    <SectionHeading
      level={value.level === "h2" ? 2 : 3}
      eyebrow={value.eyebrow || undefined}
      title={value.title}
      description={value.subtitle || undefined}
      align={value.align === "center" ? "center" : "start"}
      className={value.align === "center" ? "mx-auto max-w-3xl" : ""}
    />
  );
}
