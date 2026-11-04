// Block library v1 beyond the home page (spec US4) + the /dev/blocks fixtures.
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
const { ENHANCE_SCRIPT } = await import("@/components/shell/enhance-script");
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

  it("video: a link to YouTube that the shell script turns into the nocookie player on click", () => {
    const { container } = renderBlocks([sample("video", "youtube")]);
    expect(container.querySelector("iframe")).toBeNull();
    const play = screen.getByRole("link", { name: /Play video/ });
    expect(play).toHaveAttribute("href", "https://www.youtube.com/watch?v=dQw4w9WgXcQ");
    expect(container.querySelector("script")).toBeNull(); // no per-block scripts (003a)
    expect(play).toHaveAttribute("data-enhance", "video");
    new Function(ENHANCE_SCRIPT)();
    play.click();
    expect(container.querySelector("iframe")?.getAttribute("src")).toContain(
      "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1",
    );
  });

  it("video (library, slice 004): poster link to the embed page, swapped for an iframe on click", () => {
    const { container } = renderBlocks([sample("video", "library")], "hi");
    const play = screen.getByRole("link", { name: /वीडियो चलाएँ|Play video/ });
    expect(play).toHaveAttribute("href", "/embed/video/demo-token?locale=hi");
    expect(play).toHaveTextContent("12:34"); // duration badge
    expect(container.querySelector("script")).toBeNull();
    new Function(ENHANCE_SCRIPT)();
    play.click();
    expect(container.querySelector("iframe")?.getAttribute("src")).toBe("/embed/video/demo-token?locale=hi&autoplay=1");
  });

  it("gallery lightbox: native popovers wired to open, step through (wrapping) and close", () => {
    const { container } = renderBlocks([sample("gallery", "lightbox")]);
    const thumbs = screen.getAllByRole("button", { name: /Open image/ });
    expect(thumbs).toHaveLength(3);
    const popovers = [...container.querySelectorAll("[popover]")];
    expect(popovers.map((p) => p.getAttribute("role"))).toEqual(["dialog", "dialog", "dialog"]);
    expect(thumbs.map((b) => b.getAttribute("popovertarget"))).toEqual(popovers.map((p) => p.id));
    const last = within(popovers[2] as HTMLElement);
    expect(last.getByText("3 of 3")).toBeInTheDocument();
    expect(last.getByRole("button", { name: en.blocks.gallery.next, hidden: true })).toHaveAttribute(
      "popovertarget",
      popovers[0]!.id,
    );
    const close = last.getByRole("button", { name: en.blocks.gallery.close, hidden: true });
    expect(close).toHaveAttribute("popovertargetaction", "hide");
    // stepping hides the current image first: delegated by the shell script, no per-block script
    expect(container.querySelector("script")).toBeNull();
    expect(ENHANCE_SCRIPT).toContain("hidePopover");
  });

  it("announcement: the dismiss button stays hidden until the shell script wires it", () => {
    const { container } = renderBlocks([sample("announcement", "urgent")]);
    expect(container.querySelector("[data-dismiss]")).toHaveAttribute("hidden");
    expect(container.querySelector("script")).toBeNull();
    const bar = container.querySelector<HTMLElement>("[data-enhance=dismiss]")!;
    expect(bar.dataset.dismissKey).toBe("block-announcement");
    new Function(ENHANCE_SCRIPT)();
    container.querySelector<HTMLButtonElement>("[data-dismiss]")!.click();
    expect(localStorage.getItem("moc-announcement:block-announcement")).toBe("1");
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
