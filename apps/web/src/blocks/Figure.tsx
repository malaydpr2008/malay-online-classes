import { Picture } from "@/components/cms/Picture";
import type { BlockProps } from "./types";

/** Image with an optional caption (the lesson subset's "Image"). */
export function Figure({ value }: BlockProps<"figure">) {
  if (!value.image) return null;
  return (
    <figure>
      <Picture image={value.image} sizes="(min-width: 1024px) 48rem, 100vw" className="w-full rounded-lg" />
      {value.caption && <figcaption className="mt-2 text-sm text-muted">{value.caption}</figcaption>}
    </figure>
  );
}
