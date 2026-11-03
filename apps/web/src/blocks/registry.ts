import type { ComponentType } from "react";
import { Accordion } from "./Accordion";
import { AnnouncementBlock } from "./AnnouncementBar";
import { Callout } from "./Callout";
import { Columns } from "./Columns";
import { CtaBanner } from "./CtaBanner";
import { Divider } from "./Divider";
import { FeatureGrid } from "./FeatureGrid";
import { Gallery } from "./Gallery";
import { HeadingIntro } from "./HeadingIntro";
import { Hero, heroFrameClass } from "./Hero";
import { ImageTextSplit } from "./ImageTextSplit";
import { Quote } from "./Quote";
import { RichTextBlock } from "./RichTextBlock";
import { StatsCounter } from "./StatsCounter";
import { Testimonials } from "./Testimonials";
import { Timeline } from "./Timeline";
import { VideoEmbed } from "./VideoEmbed";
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
  testimonials: Testimonials,
  timeline: Timeline,
  image_text: ImageTextSplit,
  gallery: Gallery,
  video: VideoEmbed,
  quote: Quote,
  callout: Callout,
  faq: Accordion,
  cta_banner: CtaBanner,
  announcement: AnnouncementBlock,
  divider: Divider,
  columns: Columns,
};

/** Extra classes on a block's section (e.g. a background that spans the full width). */
export const FRAME_CLASS: { [T in BlockType]?: (value: BlockValue<T>) => string } = {
  hero: heroFrameClass,
};
