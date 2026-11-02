// Block library v1 beyond the home page (spec US4) + the /dev/blocks fixtures.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { beforeAll, describe, expect, it, vi } from "vitest";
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
const { BLOCKS } = await import("@/blocks/registry");
const { gallerySamples, THEMES } = await import("@/blocks/fixtures");

const samples = gallerySamples("en");
const sample = (type: keyof typeof samples, label: string) => samples[type].find((s) => s.label === label)!.block;

function renderBlocks(blocks: PageBlock[], locale: "en" | "hi" = "en") {
  return render(
    <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : hi} timeZone="Asia/Kolkata">
      <BlockStream blocks={blocks} locale={locale} />
    </NextIntlClientProvider>,
  );
}

beforeAll(() => {
  // jsdom has no <dialog> modal support
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) {
    this.removeAttribute("open");
  };
});

describe("gallery fixtures", () => {
  it("cover every registered block, in both languages", () => {
    expect(Object.keys(samples).sort()).toEqual(Object.keys(BLOCKS).sort());
    expect(Object.keys(gallerySamples("hi")).sort()).toEqual(Object.keys(BLOCKS).sort());
    expect(THEMES).toEqual(["default", "muted", "brand", "accent", "dark", "gradient"]);
  });

  it.each(Object.entries(samples).flatMap(([type, list]) => list.map((s) => [type, s.label, s.block] as const)))(
    "%s (%s) renders",
    (_type, _label, block) => {
      const { container } = renderBlocks([block]);
      expect(container.querySelector("section[data-block]")).not.toBeEmptyDOMElement();
    },
  );

  it("Hindi samples render Devanagari text", () => {
    const { container } = renderBlocks([gallerySamples("hi").timeline[0]!.block], "hi");
    expect(container.textContent).toMatch(/[ऀ-ॿ]/);
    expect(screen.getByText(hi.blocks.timeline.done)).toBeInTheDocument();
  });
});

describe("library blocks", () => {
  it("testimonials carousel is a focusable, labelled scroll region of figures", () => {
    renderBlocks([sample("testimonials", "carousel")]);
    const region = screen.getByRole("region", { name: en.blocks.testimonials.region });
    expect(region).toHaveAttribute("tabindex", "0");
    expect(within(region).getAllByRole("figure")).toHaveLength(3);
  });

  it("timeline shows each status as text, not colour alone", () => {
    renderBlocks([sample("timeline", "vertical")]);
    for (const status of ["done", "in_progress", "planned"] as const) {
      expect(screen.getByText(en.blocks.timeline[status])).toBeInTheDocument();
    }
  });

  it("callouts announce their kind", () => {
    renderBlocks([sample("callout", "exam-tip")]);
    expect(screen.getByRole("note", { name: en.blocks.callout["exam-tip"] })).toBeInTheDocument();
  });

  it("video: a play link to YouTube; the player iframe only after the visitor plays it", () => {
    renderBlocks([sample("video", "youtube")]);
    expect(document.querySelector("iframe")).toBeNull();
    const play = screen.getByRole("link", { name: /Play video/ });
    expect(play).toHaveAttribute("href", "https://www.youtube.com/watch?v=dQw4w9WgXcQ");
    fireEvent.click(play);
    const frame = document.querySelector("iframe")!;
    expect(frame.src).toContain("https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1");
    expect(frame).toHaveAttribute("title");
  });

  it("gallery lightbox: opens a dialog, moves with arrows, closes back to its thumbnail", () => {
    renderBlocks([sample("gallery", "lightbox")]);
    const thumbs = screen.getAllByRole("button", { name: /Open image/ });
    expect(thumbs).toHaveLength(3);
    fireEvent.click(thumbs[1]!);
    const dialog = document.querySelector("dialog")!;
    expect(dialog).toHaveAttribute("open");
    expect(within(dialog).getByText("2 of 3")).toBeInTheDocument();
    fireEvent.keyDown(dialog, { key: "ArrowRight" });
    expect(within(dialog).getByText("3 of 3")).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: en.blocks.gallery.next }));
    expect(within(dialog).getByText("1 of 3")).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: en.blocks.gallery.close }));
    expect(dialog).not.toHaveAttribute("open");
    expect(document.activeElement).toBe(thumbs[0]);
  });

  it("announcement: the dismiss button stays hidden until its script runs; the script is inline", () => {
    const { container } = renderBlocks([sample("announcement", "urgent")]);
    expect(container.querySelector("[data-dismiss]")).toHaveAttribute("hidden");
    const script = container.querySelector("script")!;
    expect(script.textContent).toContain("localStorage");
    expect(script.textContent).toContain("moc-announcement:block-announcement");
  });

  it("columns render their nested blocks without section frames", () => {
    const { container } = renderBlocks([sample("columns", "1-1-1")]);
    expect(container.querySelectorAll("section[data-block]")).toHaveLength(1);
    expect(container.querySelectorAll('div[data-block="rich_text"]')).toHaveLength(2);
    expect(container.querySelectorAll('div[data-block="callout"]')).toHaveLength(1);
  });

  it("dividers: only the line is a separator for assistive tech", () => {
    const { container } = renderBlocks(["line", "dots", "wave", "space"].map((s) => sample("divider", s)));
    expect(screen.getAllByRole("separator")).toHaveLength(1);
    expect(container.querySelectorAll('[aria-hidden="true"]').length).toBeGreaterThanOrEqual(3);
  });
});
