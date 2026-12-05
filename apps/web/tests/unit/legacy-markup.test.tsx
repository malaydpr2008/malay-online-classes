// Slice 018a (research R14, SC-002): the markup of every block with CMS buttons or cards, frozen before the layout
// tools changed buttons and cards. Existing content (legacy "primary"/"secondary" buttons, no card style) must keep
// rendering byte-identical markup. Only the samples listed here are frozen; new samples need no snapshot.
import { renderToStaticMarkup } from "react-dom/server";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import en from "../../messages/en.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, prefetch: _p, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { BlockStream } = await import("@/blocks/BlockStream");
const { gallerySamples } = await import("@/blocks/fixtures");

const FROZEN = {
  hero: ["centered", "split-image", "gradient-mesh"],
  cta_banner: ["simple", "with-image", "gradient"],
  image_text: ["image left", "image right"],
  feature_grid: ["icon", "image", "numbered", "group"],
  testimonials: ["carousel", "masonry", "single"],
  instructor_spotlight: ["single", "grid"],
  goal_progress: ["one goal", "two goals, one reached"],
  supporters_wall: ["three supporters"],
} as const;

const samples = gallerySamples("en");

describe("legacy markup (no visual change for existing content)", () => {
  const cases = Object.entries(FROZEN).flatMap(([type, labels]) => labels.map((label) => [type, label] as const));
  it.each(cases)("%s (%s)", (type, label) => {
    const sample = samples[type as keyof typeof samples].find((s) => s.label === label);
    expect(sample, `${type}/${label} fixture`).toBeDefined();
    const html = renderToStaticMarkup(
      <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
        <BlockStream blocks={[sample!.block]} locale="en" />
      </NextIntlClientProvider>,
    );
    expect(html).toMatchSnapshot();
  });
});
