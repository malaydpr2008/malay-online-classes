import { useTranslations } from "next-intl";
import { renderMath } from "@/lib/math";
import type { BlockProps } from "./types";

/** #18 Math — a display formula typeset as MathML on the server; invalid LaTeX shows its source. */
export function MathFormula({ value }: BlockProps<"math">) {
  const t = useTranslations("blocks.math");
  const html = renderMath(value.latex, true);
  return (
    <figure className="math-block overflow-x-auto py-2 text-center text-text">
      {html ? (
        <div className="text-xl" dangerouslySetInnerHTML={{ __html: html }} />
      ) : (
        <p>
          <code className="font-mono">{value.latex}</code> <span className="text-sm text-muted">({t("error")})</span>
        </p>
      )}
      {value.caption && <figcaption className="mt-2 text-sm text-muted">{value.caption}</figcaption>}
    </figure>
  );
}
