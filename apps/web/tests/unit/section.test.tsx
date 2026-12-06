// Slice 018a US1: Section block #38 (contracts/blocks.md).
import { render } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import en from "../../messages/en.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { BlockStream } = await import("@/blocks/BlockStream");
const { gallerySamples } = await import("@/blocks/fixtures");

const samples = gallerySamples("en").section;
const sample = (label: string) => samples.find((s) => s.label === label)!.block;

function renderBlocks(blocks: PageBlock[]) {
  return render(
    <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
      <BlockStream blocks={blocks} locale="en" />
    </NextIntlClientProvider>,
  );
}

const grid = (container: HTMLElement) => container.querySelector("[data-section-grid]")!;

describe("Section", () => {
  it.each([
    ["1", "grid-cols-1", 1],
    ["1-1", "@2xl:grid-cols-2", 2],
    ["2-1", "@2xl:grid-cols-[2fr_1fr]", 2],
    ["1-2", "@2xl:grid-cols-[1fr_2fr]", 2],
    ["1-1-1", "@3xl:grid-cols-3", 3],
    ["1-1-1-1", "@5xl:grid-cols-4", 4],
  ])("layout %s → %s with %i columns", (layout, cls, count) => {
    const { container } = renderBlocks([sample(layout)]);
    expect(grid(container).className).toContain(cls);
    expect(grid(container).children).toHaveLength(count);
    expect(container.querySelector("[data-section-grid]")!.closest(".\\@container")).not.toBeNull();
  });

  it("aligns columns vertically", () => {
    expect(grid(renderBlocks([sample("2-1, centred")]).container).className).toContain("items-center");
    expect(grid(renderBlocks([sample("1-2, bottom")]).container).className).toContain("items-end");
    expect(grid(renderBlocks([sample("1")]).container).className).toContain("items-start");
  });

  it("nests blocks without their own section frame", () => {
    const { container } = renderBlocks([sample("1-1-1")]);
    expect(container.querySelectorAll("section[data-block]")).toHaveLength(1);
    expect(grid(container).querySelector('[data-block="callout"]')).not.toBeNull();
  });

  it("draws a background photo under the theme overlay, eager only when first", () => {
    const photo = sample("background photo");
    const first = renderBlocks([photo]).container;
    const section = first.querySelector('section[data-block="section"]')!;
    expect(section.className).toContain("isolate");
    expect(first.querySelector(".section-overlay")?.className).toContain("bg-bg");
    expect(first.querySelector("img")?.getAttribute("loading")).toBe("eager");
    const later = renderBlocks([sample("1"), { ...photo, id: "second" }]).container;
    expect(later.querySelector(".section-overlay")).not.toBeNull();
    const imgs = [...later.querySelectorAll("img")];
    expect(imgs.at(-1)?.getAttribute("loading")).toBe("lazy");
  });

  it("shows the heading only when the API sends one", () => {
    expect(renderBlocks([sample("2-1")]).container.querySelector("h2")).not.toBeNull();
    expect(renderBlocks([sample("1-2")]).container.querySelector("h2")).toBeNull();
  });

  it("keeps an empty column as an empty grid cell", () => {
    const value = (sample("1-1") as Extract<PageBlock, { type: "section" }>).value;
    const block = { ...sample("1-1"), value: { ...value, columns: [value.columns[0]!, { blocks: [] }] } } as PageBlock;
    const cells = grid(renderBlocks([block]).container).children;
    expect(cells).toHaveLength(2);
    expect(cells[1]).toBeEmptyDOMElement();
  });
});
