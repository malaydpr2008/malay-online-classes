// Slice 018a US2: button styles, sizes and icons; card styles; the button row (contracts/blocks.md).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { render } from "@testing-library/react";
import type { Schemas } from "@moc/api-client";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { NextIntlClientProvider } from "next-intl";
import type { PageBlock } from "@/lib/cms";
import en from "../../messages/en.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, prefetch: _p, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { CtaButton } = await import("@/components/cms/CmsLink");
const { BUTTON_ICONS } = await import("@/blocks/icons");
const { BlockStream } = await import("@/blocks/BlockStream");
const { gallerySamples } = await import("@/blocks/fixtures");
const { cardClasses } = await import("@/components/ui/card");

const link = { label: "Courses", href: "/courses", external: false };
const button = (over: Partial<Schemas["Cta"]>): Schemas["Cta"] => ({
  link,
  style: "solid",
  size: "lg",
  icon: null,
  ...over,
});

describe("CMS buttons", () => {
  it.each([
    ["solid", "bg-accent"],
    ["outline", "border-border"],
    ["ghost", "hover:bg-surface-2"],
    ["link", "underline"],
  ] as const)("%s uses the kit's %s look", (style, cls) => {
    const a = render(<CtaButton cta={button({ style })} />).container.querySelector("a")!;
    expect(a.className).toContain(cls);
    expect(a.getAttribute("href")).toBe("/courses");
  });

  it.each([
    ["sm", "min-h-9"],
    ["md", "min-h-11"],
    ["lg", "min-h-12"],
  ] as const)("size %s → %s", (size, cls) => {
    expect(render(<CtaButton cta={button({ size })} />).container.querySelector("a")!.className).toContain(cls);
  });

  it("puts arrows after the label and other icons before it, hidden from screen readers", () => {
    const arrow = render(<CtaButton cta={button({ icon: "arrow-right" })} />).container.querySelector("a")!;
    expect(arrow.lastElementChild?.tagName.toLowerCase()).toBe("svg");
    expect(arrow.textContent).toBe("Courses");
    const phone = render(<CtaButton cta={button({ icon: "phone", size: "sm" })} />).container.querySelector("a")!;
    const svg = phone.firstElementChild!;
    expect(svg.tagName.toLowerCase()).toBe("svg");
    expect(svg.getAttribute("aria-hidden")).toBe("true");
    expect(svg.getAttribute("class")).toContain("size-4");
  });

  it("offers exactly the icons the API documents", () => {
    const schema = readFileSync(join(__dirname, "../../../../packages/api-client/schema.yml"), "utf8");
    const cta = schema.slice(schema.indexOf("\n    Cta:\n"));
    const icons = cta.slice(cta.indexOf("icon:"), cta.indexOf("required:")).match(/- ([a-z-]+)\n/g)!;
    expect(Object.keys(BUTTON_ICONS).sort()).toEqual(icons.map((line) => line.slice(2, -1)).sort());
  });
});

describe("card styles", () => {
  it("elevated is today's card, outlined drops the shadow, plain drops border and background", () => {
    expect(cardClasses({ variant: "default" })).toContain("shadow-sm");
    expect(cardClasses({ variant: "outlined" })).toContain("border-border");
    expect(cardClasses({ variant: "outlined" })).not.toContain("shadow");
    expect(cardClasses({ variant: "plain" })).not.toContain("border");
    expect(cardClasses({ variant: "plain" })).toContain("bg-transparent");
  });

  it("grid blocks apply the chosen style to every card", () => {
    const samples = gallerySamples("en").feature_grid;
    const plain = samples.find((s) => s.label.endsWith("plain cards"))!.block;
    const { container } = render(
      <NextIntlClientProvider locale="en" messages={en} timeZone="Asia/Kolkata">
        <BlockStream blocks={[plain]} locale="en" />
      </NextIntlClientProvider>,
    );
    const cards = [...container.querySelectorAll("li")];
    expect(cards.length).toBeGreaterThan(0);
    for (const card of cards) expect(card.className).toContain("bg-transparent");
  });
});

describe("button row", () => {
  it("lays out its buttons in one wrapping row, aligned as chosen", () => {
    const block = gallerySamples("en").button_row.find((s) => s.label === "ghost")!.block as PageBlock;
    const { container } = render(<BlockStream blocks={[block]} locale="en" />);
    const row = container.querySelector('[data-block="button_row"] > div > div')!;
    expect(row.className).toContain("flex-wrap");
    expect(row.className).toContain("justify-center");
    expect(row.querySelectorAll("a")).toHaveLength(3);
  });
});
