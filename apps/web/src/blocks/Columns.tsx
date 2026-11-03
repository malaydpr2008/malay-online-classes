import { BlockStream } from "./BlockStream";
import type { BlockProps } from "./types";

const RATIO = {
  "1-1": "md:grid-cols-2",
  "2-1": "md:grid-cols-[2fr_1fr]",
  "1-2": "md:grid-cols-[1fr_2fr]",
  "1-1-1": "md:grid-cols-3",
} as const;

/** #33 Columns — 2 or 3 columns of nested simple blocks (rendered without their own section frame). */
export function Columns({ value, locale }: BlockProps<"columns">) {
  return (
    <div className={`grid gap-8 ${RATIO[value.ratio]}`}>
      {value.columns.map((column, i) => (
        <div key={i} className="space-y-6">
          <BlockStream blocks={column.blocks} locale={locale} nested />
        </div>
      ))}
    </div>
  );
}
