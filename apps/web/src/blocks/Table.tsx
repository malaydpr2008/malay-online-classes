import { useTranslations } from "next-intl";
import { domId } from "./tabs-script";
import type { BlockProps } from "./types";

/** #19 Table — header cells announced as headers; scrolls inside its own region on narrow screens. */
export function Table({ value, id }: BlockProps<"table">) {
  const t = useTranslations("blocks.table");
  const [head, ...rest] = value.header_row ? value.rows : [undefined, ...value.rows];
  const captionId = `table-${domId(id)}-caption`;
  return (
    <div
      role="region"
      aria-labelledby={value.caption ? captionId : undefined}
      aria-label={value.caption ? undefined : t("label")}
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- scrollable: keyboard users must reach it
      tabIndex={0}
      className="overflow-x-auto rounded-lg border border-border"
    >
      <table className="w-full border-collapse text-start text-sm text-text">
        {value.caption && (
          <caption id={captionId} className="px-4 py-3 text-start font-semibold">
            {value.caption}
          </caption>
        )}
        {head && (
          <thead className="bg-surface-2">
            <tr>
              {head.map((cell, i) => (
                <th key={i} scope="col" className="border-b border-border px-4 py-3 text-start font-semibold">
                  {cell}
                </th>
              ))}
            </tr>
          </thead>
        )}
        <tbody>
          {rest.map((row, r) => (
            <tr key={r} className={value.striped && r % 2 === 1 ? "bg-surface-2/60" : undefined}>
              {(row ?? []).map((cell, c) =>
                c === 0 && value.first_col_header ? (
                  <th key={c} scope="row" className="border-b border-border px-4 py-3 text-start font-semibold">
                    {cell}
                  </th>
                ) : (
                  <td key={c} className="border-b border-border px-4 py-3">
                    {cell}
                  </td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
