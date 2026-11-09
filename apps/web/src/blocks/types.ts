import type { Locale } from "@/i18n/routing";
import type { PageBlock } from "@/lib/cms";

export type BlockType = PageBlock["type"];
export type BlockValue<T extends BlockType> = Extract<PageBlock, { type: T }>["value"];

export type BlockProps<T extends BlockType> = {
  value: BlockValue<T>;
  id: string;
  /** Position in the page body: the first hero is the page's h1. */
  index: number;
  locale: Locale;
  /** Rendered inside a Columns block. */
  nested?: boolean;
  /** Rendered by the CMS preview route: blocks may show Editor-only notices (slice 009). */
  preview?: boolean;
};
