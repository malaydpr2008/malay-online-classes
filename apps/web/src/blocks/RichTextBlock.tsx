import { RichText } from "@/components/cms/RichText";
import { renderInlineMath } from "@/lib/math";
import type { BlockProps } from "./types";

/** #2 Rich text — prose; inline formulas written as \( … \) become MathML (research R12). */
export function RichTextBlock({ value }: BlockProps<"rich_text">) {
  return <RichText html={renderInlineMath(value.body)} className="text-text" />;
}
