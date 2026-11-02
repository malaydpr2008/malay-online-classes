import { RichText } from "@/components/cms/RichText";
import type { BlockProps } from "./types";

/** #2 Rich text — prose. */
export function RichTextBlock({ value }: BlockProps<"rich_text">) {
  return <RichText html={value.body} className="text-text" />;
}
