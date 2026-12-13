import { Fragment, type ComponentType, type ReactNode } from "react";
import type { Locale } from "@/i18n/routing";
import type { PageBlock } from "@/lib/cms";
import { firstFaqSchemaOnly } from "@/lib/jsonld";
import { BlockFrame } from "./BlockFrame";
import { BLOCKS, FRAME_CLASS } from "./registry";
import type { BlockProps, BlockType } from "./types";

const warned = new Set<string>();

type AnyBlock = { type: string; id: string; value: PageBlock["value"] };

/** Renders a CMS body. Block types this web build doesn't know are skipped, not fatal (FR-020). */
export function BlockStream({
  blocks,
  locale,
  nested = false,
  preview = false,
  afterFirst,
}: {
  blocks: AnyBlock[];
  locale: Locale;
  nested?: boolean;
  preview?: boolean;
  /** Server markup drawn after the first block (the Shreeji Tutorials door, slice 026c). */
  afterFirst?: ReactNode;
}) {
  const known = firstFaqSchemaOnly(blocks).filter((block) => {
    if (block.type in BLOCKS) return true;
    if (!warned.has(block.type)) {
      warned.add(block.type);
      console.warn(`cms: no component for block type "${block.type}" — skipped`);
    }
    return false;
  });
  return known.map((block, index) => {
    const Component = BLOCKS[block.type as BlockType] as ComponentType<BlockProps<BlockType>>;
    const frameClass = FRAME_CLASS[block.type as BlockType] as ((value: unknown) => string) | undefined;
    const frame = (
      <BlockFrame
        key={block.id}
        type={block.type}
        options={block.value.options}
        nested={nested}
        className={frameClass?.(block.value) ?? ""}
      >
        <Component value={block.value} id={block.id} index={index} locale={locale} nested={nested} preview={preview} />
      </BlockFrame>
    );
    return index === 0 && afterFirst ? (
      <Fragment key={block.id}>
        {frame}
        {afterFirst}
      </Fragment>
    ) : (
      frame
    );
  });
}
