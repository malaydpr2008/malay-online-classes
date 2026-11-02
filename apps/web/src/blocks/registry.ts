import type { ComponentType } from "react";
import { Accordion } from "./Accordion";
import { CtaBanner } from "./CtaBanner";
import { FeatureGrid } from "./FeatureGrid";
import { HeadingIntro } from "./HeadingIntro";
import { Hero, heroFrameClass } from "./Hero";
import { RichTextBlock } from "./RichTextBlock";
import { StatsCounter } from "./StatsCounter";
import type { BlockProps, BlockType, BlockValue } from "./types";

/**
 * One backend block = one component (constitution IV). Keys are the API `type` names; the mapped
 * type makes a missing component a type error when the generated client gains a block.
 */
export const BLOCKS: { [T in BlockType]: ComponentType<BlockProps<T>> } = {
  hero: Hero,
  rich_text: RichTextBlock,
  heading: HeadingIntro,
  feature_grid: FeatureGrid,
  stats: StatsCounter,
  cta_banner: CtaBanner,
  faq: Accordion,
};

/** Extra classes on a block's section (e.g. a background that spans the full width). */
export const FRAME_CLASS: { [T in BlockType]?: (value: BlockValue<T>) => string } = {
  hero: heroFrameClass,
};
