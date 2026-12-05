import type { ComponentType } from "react";
import { Accordion } from "./Accordion";
import { AnnouncementBlock } from "./AnnouncementBar";
import { ButtonRow } from "./ButtonRow";
import { Callout } from "./Callout";
import { Code } from "./Code";
import { Columns } from "./Columns";
import { ContactMap } from "./ContactMap";
import { ArticleList } from "./ArticleListBlock";
import { CourseCarousel, PathShowcase } from "./CourseListing";
import { CtaBanner } from "./CtaBanner";
import { ContinueLearning } from "./ContinueLearning";
import { Divider } from "./Divider";
import { Downloads } from "./Downloads";
import { FeatureGrid } from "./FeatureGrid";
import { Figure } from "./Figure";
import { Gallery } from "./Gallery";
import { HeadingIntro } from "./HeadingIntro";
import { Hero, heroFrameClass } from "./Hero";
import { ImageTextSplit } from "./ImageTextSplit";
import { MathFormula } from "./MathFormula";
import { QaHighlights } from "./QaHighlights";
import { Quote } from "./Quote";
import { RichTextBlock } from "./RichTextBlock";
import { StatsCounter } from "./StatsCounter";
import { Table } from "./Table";
import { Tabs } from "./Tabs";
import { Testimonials } from "./Testimonials";
import { GoalProgress } from "./GoalProgress";
import { InstituteGallery } from "./InstituteGallery";
import { InstructorSpotlight } from "./InstructorSpotlight";
import { LogoStrip } from "./LogoStrip";
import { Section, sectionFrameClass } from "./Section";
import { SupportersWall } from "./SupportersWall";
import { Timeline } from "./Timeline";
import { UpiDonation } from "./UpiDonation";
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
  continue_learning: ContinueLearning,
  columns: Columns,
  // slice 003
  figure: Figure,
  code: Code,
  math: MathFormula,
  table: Table,
  tabs: Tabs,
  downloads: Downloads,
  course_carousel: CourseCarousel,
  article_list: ArticleList,
  path_showcase: PathShowcase,
  // slice 007
  qa_highlights: QaHighlights,
  // slice 009
  upi_donation: UpiDonation,
  goal_progress: GoalProgress,
  instructor_spotlight: InstructorSpotlight,
  logo_strip: LogoStrip,
  supporters_wall: SupportersWall,
  // slice 017
  contact_map: ContactMap,
  institute_gallery: InstituteGallery,
  // slice 018a
  section: Section,
  button_row: ButtonRow,
};

/** Extra classes on a block's section (e.g. a background that spans the full width). */
export const FRAME_CLASS: { [T in BlockType]?: (value: BlockValue<T>) => string } = {
  hero: heroFrameClass,
  continue_learning: () => "continue-frame",
  section: sectionFrameClass,
};
