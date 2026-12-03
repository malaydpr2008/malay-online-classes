// Slice 017 blocks: #28 Contact & map and #36 Institute gallery (contracts/blocks.md), and the
// floating WhatsApp button. Server components rendered without any client code.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";

vi.mock("@/i18n/navigation", () => ({
  Link: ({ href, children, ...rest }: { href: string; children: ReactNode; [key: string]: unknown }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { BlockStream } = await import("@/blocks/BlockStream");
const { gallerySamples } = await import("@/blocks/fixtures");
const { InstituteWhatsApp } = await import("@/components/institute/InstituteWhatsApp");

const samples = gallerySamples("en");
const sample = (type: "contact_map" | "institute_gallery", label: string) =>
  samples[type].find((s) => s.label === label)!.block;

function wrap(children: ReactNode, locale: "en" | "hi" = "en") {
  return render(
    <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : hi} timeZone="Asia/Kolkata">
      {children}
    </NextIntlClientProvider>,
  );
}

const renderBlocks = (blocks: PageBlock[], locale: "en" | "hi" = "en") =>
  wrap(<BlockStream blocks={blocks} locale={locale} />, locale);

function withValue(block: PageBlock, value: Record<string, unknown>): PageBlock {
  return { ...block, value: { ...block.value, ...value } } as PageBlock;
}

describe("#28 Contact & map", () => {
  it("shows the address, hours and the three actions from the API, and embeds no map", () => {
    const { container } = renderBlocks([sample("contact_map", "all contact routes")]);
    const t = en.blocks.contactMap;
    expect(screen.getByRole("heading", { name: t.visitUs })).toBeInTheDocument();
    expect(container.querySelector("address")).toHaveTextContent("BM70, New Colony");
    expect(screen.getByText("10 am – 8 pm · Mon–Sat")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: t.whatsapp })).toHaveAttribute(
      "href",
      "https://wa.me/910000000000?text=Hello",
    );
    expect(screen.getByRole("link", { name: t.call })).toHaveAttribute("href", "tel:+919000000000");
    const directions = screen.getByRole("link", { name: new RegExp(`^${t.directions}\\s*\\(opens in a new tab\\)$`) });
    expect(directions).toHaveAttribute("target", "_blank");
    expect(directions.getAttribute("rel")).toContain("noopener");
    expect(container.querySelector("iframe")).toBeNull();
    const sources = [...container.querySelectorAll("[src]")].map((el) => el.getAttribute("src") ?? "");
    expect(sources.filter((src) => /^https?:/.test(src))).toEqual([]);
  });

  it("leaves out what the record lacks, and renders nothing without a record", () => {
    renderBlocks([sample("contact_map", "WhatsApp only, no hours")]);
    const t = en.blocks.contactMap;
    expect(screen.getByRole("link", { name: t.whatsapp })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: t.call })).toBeNull();
    expect(screen.queryByRole("link", { name: new RegExp(t.directions) })).toBeNull();
    expect(screen.queryByText(/10 am/)).toBeNull();

    const { container } = renderBlocks([withValue(sample("contact_map", "all contact routes"), { institute: null })]);
    expect(container.querySelector("[data-ui='contact-map']")).toBeNull();
  });

  it("reads in Hindi", () => {
    renderBlocks([gallerySamples("hi").contact_map[0]!.block], "hi");
    expect(screen.getByRole("heading", { name: hi.blocks.contactMap.visitUs })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: hi.blocks.contactMap.whatsapp })).toBeInTheDocument();
  });
});

describe("#36 Institute gallery", () => {
  const t = en.blocks.instituteGallery;

  it("renders nothing without collections", () => {
    const { container } = renderBlocks([withValue(sample("institute_gallery", "one collection"), { collections: [] })]);
    expect(container.querySelector("[data-ui='institute-gallery']")).toBeNull();
    expect(screen.queryByRole("heading", { name: t.heading })).toBeNull();
  });

  it("one collection: a sub-heading, no tab list, no filter", () => {
    const { container } = renderBlocks([sample("institute_gallery", "one collection")]);
    expect(container.querySelector("[data-tablist]")).toBeNull();
    expect(screen.getByRole("heading", { name: t.photos, level: 3 })).toBeInTheDocument();
    expect(screen.queryByRole("group", { name: t.filter })).toBeNull();
    expect(screen.queryByRole("link", { name: t.fullGallery })).toBeNull();
  });

  it("three collections: tabs for the shell script, a program filter and tap-to-play films", () => {
    const { container } = renderBlocks([sample("institute_gallery", "three collections, filter")]);
    const tabs = container.querySelector("[data-enhance='tabs']")!;
    expect(tabs).toHaveAttribute("data-tab-count", "3");
    const buttons = [...tabs.querySelectorAll("[data-tab]")].map((b) => b.textContent);
    expect(buttons).toEqual([t.photos, t.work, t.films]);

    const filter = screen.getByRole("group", { name: t.filter });
    const radios = within(filter).getAllByRole("radio");
    expect(radios.map((r) => (r as HTMLInputElement).value)).toEqual(["all", "art", "animation"]);
    expect(radios[0]).toBeChecked();
    expect(within(filter).getByRole("radio", { name: "Basic animation (2)" })).toBeInTheDocument();
    const programs = [...container.querySelectorAll("[data-gallery-filter] li[data-program]")].map((li) =>
      li.getAttribute("data-program"),
    );
    expect(programs).toEqual(["art", "animation", "art", "animation"]);

    const film = container.querySelector("a[data-enhance='video']")!;
    expect(film.getAttribute("href")).toBe("/embed/video/demo-token?locale=en");
    expect(container.querySelector("iframe")).toBeNull();
    expect(screen.getByRole("link", { name: t.fullGallery })).toHaveAttribute("href", "/institute/gallery");
  });

  it("the filter CSS covers every program the API can send", () => {
    const css = readFileSync(resolve(__dirname, "../../src/styles/globals.css"), "utf8");
    for (const key of ["school-english", "college-english", "art", "animation", "game-dev"]) {
      expect(css).toContain(`input[value="${key}"]:checked) [data-program]:not([data-program="${key}"])`);
    }
  });
});

describe("floating WhatsApp button", () => {
  it("is a labelled link above the tab bar, hidden from md, and absent without a number", () => {
    wrap(<InstituteWhatsApp href="https://wa.me/910000000000?text=Hello" />);
    const link = screen.getByRole("link", { name: en.institute.fab });
    expect(link).toHaveAttribute("href", "https://wa.me/910000000000?text=Hello");
    expect(link.className).toContain("md:hidden");
    expect(link.className).toContain("fixed");

    const { container } = wrap(<InstituteWhatsApp href={null} />);
    expect(container).toBeEmptyDOMElement();
  });
});
