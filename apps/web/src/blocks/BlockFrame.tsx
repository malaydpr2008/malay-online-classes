import type { Schemas } from "@moc/api-client";
import type { ReactNode } from "react";

type Options = Schemas["CommonOptions"];

// Shared block options (FR-009) → token classes. Theme palettes are scoped in styles/tokens.css.
const THEME: Record<Options["theme"], string> = {
  default: "",
  muted: "bg-surface-2",
  accent: "bg-accent-soft",
  brand: "block-brand bg-bg text-text",
  dark: "block-dark bg-bg text-text",
  gradient: "block-brand block-gradient bg-bg text-text",
};
const SPACING: Record<Options["spacing"], string> = {
  none: "",
  sm: "py-6 md:py-8",
  md: "py-10 md:py-14",
  lg: "py-14 md:py-20",
  xl: "py-20 md:py-28",
};
const WIDTH: Record<Options["width"], string> = {
  narrow: "mx-auto max-w-3xl px-4 sm:px-6",
  default: "mx-auto max-w-6xl px-4 sm:px-6",
  wide: "mx-auto max-w-7xl px-4 sm:px-6",
  "full-bleed": "",
};
const VISIBLE: Record<Options["visible_on"], string> = {
  all: "",
  desktop: "hidden md:block",
  mobile: "md:hidden",
};

/** The section around every block; nested blocks (inside Columns) only keep anchor and visibility. */
export function BlockFrame({
  type,
  options,
  nested = false,
  className = "",
  children,
}: {
  type: string;
  options: Options;
  nested?: boolean;
  className?: string;
  children: ReactNode;
}) {
  const id = options.anchor_id || undefined;
  if (nested) {
    return (
      <div data-block={type} id={id} className={`scroll-mt-24 ${VISIBLE[options.visible_on]}`.trim()}>
        {children}
      </div>
    );
  }
  return (
    <section
      data-block={type}
      data-theme={options.theme}
      data-spacing={options.spacing}
      id={id}
      className={`scroll-mt-24 ${THEME[options.theme]} ${SPACING[options.spacing]} ${VISIBLE[options.visible_on]} ${className}`.trim()}
    >
      <div className={WIDTH[options.width]}>{children}</div>
    </section>
  );
}
