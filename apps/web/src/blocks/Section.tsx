import { Picture } from "@/components/cms/Picture";
import { SectionHeading } from "@/components/ui/section-heading";
import { BlockStream } from "./BlockStream";
import type { BlockProps } from "./types";

// Layouts respond to the width the Section has (container queries, research R6): a Section in the narrow article
// column stacks sooner than one on a full page. Every entry is a literal so Tailwind generates it.
const LAYOUT = {
  "1": "grid-cols-1",
  "1-1": "@2xl:grid-cols-2",
  "2-1": "@2xl:grid-cols-[2fr_1fr]",
  "1-2": "@2xl:grid-cols-[1fr_2fr]",
  "1-1-1": "@3xl:grid-cols-3",
  "1-1-1-1": "@2xl:grid-cols-2 @5xl:grid-cols-4",
} as const;

const ALIGN = { start: "items-start", center: "items-center", end: "items-end" } as const;

// the overlay is the Section theme's own background (scoped tokens), at the fixed --section-overlay opacity (R7)
const OVERLAY = {
  default: "bg-bg",
  muted: "bg-surface-2",
  accent: "bg-accent-soft",
  brand: "bg-bg",
  dark: "bg-bg",
  gradient: "bg-bg",
} as const;

type SectionValue = BlockProps<"section">["value"];

/** Classes on the Section's band: a background photo needs its own stacking context. */
export function sectionFrameClass(value: SectionValue): string {
  return value.background ? "relative isolate overflow-hidden" : "";
}

/** #38 Section — a themed band with a heading and a grid of nested blocks (slice 018a, contracts/blocks.md). */
export function Section({ value, index, locale, preview }: BlockProps<"section">) {
  const heading = value.heading;
  return (
    <>
      {value.background && (
        <>
          <Picture image={value.background} sizes="100vw" priority={index === 0} fill className="-z-20" />
          <div
            aria-hidden="true"
            className={`section-overlay absolute inset-0 -z-10 ${OVERLAY[value.options.theme]}`}
          />
        </>
      )}
      {heading && (
        <SectionHeading
          eyebrow={heading.eyebrow || undefined}
          title={heading.title || undefined}
          description={heading.subtitle || undefined}
          align={heading.align}
          className="mb-8 md:mb-10"
        />
      )}
      <div className="@container">
        <div data-section-grid="" className={`grid gap-8 ${LAYOUT[value.layout]} ${ALIGN[value.align]}`}>
          {value.columns.map((column, i) => (
            <div key={i} className="min-w-0 space-y-6 empty:hidden @2xl:empty:block">
              <BlockStream blocks={column.blocks} locale={locale} nested preview={preview} />
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
