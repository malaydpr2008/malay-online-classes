import "server-only";
import katex from "katex";

/**
 * LaTeX → MathML on the server (research R12). MathML renders natively in current browsers and is
 * read by screen readers, so no KaTeX CSS, fonts or browser code are needed. Server-only: importing
 * this from a client component is a build error.
 */
export function renderMath(latex: string, displayMode: boolean): string | null {
  try {
    return katex.renderToString(latex, { output: "mathml", displayMode, throwOnError: true, strict: "ignore" });
  } catch {
    return null;
  }
}

const INLINE = /\\\(([\s\S]+?)\\\)/g;
const ESCAPED: Record<string, string> = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#39;": "'" };

/** Inline formulas written as \( … \) in sanitised rich text → MathML; invalid ones stay as text. */
export function renderInlineMath(html: string): string {
  if (!html.includes("\\(")) return html;
  return html.replace(INLINE, (whole, source: string) => {
    const latex = source.replace(/&(amp|lt|gt|quot|#39);/g, (entity) => ESCAPED[entity] ?? entity);
    return renderMath(latex, false) ?? whole;
  });
}
