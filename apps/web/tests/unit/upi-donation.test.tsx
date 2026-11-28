// Slice 009 US1: the UPI card (#24) and its QR (research R2–R7, SC-002).
import { render, screen, within } from "@testing-library/react";
import jsQR from "jsqr";
import { NextIntlClientProvider } from "next-intl";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import type { PageBlock } from "@/lib/cms";
import { qrMatrix, qrPath } from "@/lib/qr";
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

const LINK =
  "upi://pay?pa=malay.classes@okaxis&pn=Malay%20Online%20Classes&cu=INR&tn=Donation%20to%20Malay%20Online%20Classes";

/** Rasterise the module matrix (4 px per module, quiet zone included) and decode it like a phone would. */
function decode(text: string): string | null {
  const matrix = qrMatrix(text);
  const scale = 4;
  const size = matrix.length * scale;
  const pixels = new Uint8ClampedArray(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const value = matrix[Math.floor(y / scale)]![Math.floor(x / scale)] ? 0 : 255;
      const i = (y * size + x) * 4;
      pixels[i] = pixels[i + 1] = pixels[i + 2] = value;
      pixels[i + 3] = 255;
    }
  }
  return jsQR(pixels, size, size)?.data ?? null;
}

function sample(locale: "en" | "hi", label: string): PageBlock {
  return gallerySamples(locale).upi_donation.find((s) => s.label === label)!.block;
}

function renderBlock(block: PageBlock, locale: "en" | "hi" = "en", preview = false) {
  return render(
    <NextIntlClientProvider locale={locale} messages={locale === "en" ? en : hi} timeZone="Asia/Kolkata">
      <BlockStream blocks={[block]} locale={locale} preview={preview} />
    </NextIntlClientProvider>,
  );
}

describe("QR", () => {
  it("decodes back to exactly the UPI link", () => {
    expect(decode(LINK)).toBe(LINK);
  });

  it("decodes a Hindi payee exactly", () => {
    const link = "upi://pay?pa=a@ybl&pn=%E0%A4%AE%E0%A4%B2%E0%A4%AF&cu=INR";
    expect(decode(link)).toBe(link);
  });

  it("has a 4-module quiet zone and draws only dark runs", () => {
    const matrix = qrMatrix(LINK);
    for (const row of [0, 1, 2, 3]) expect(matrix[row]!.every((dark) => !dark)).toBe(true);
    const { size, path } = qrPath(LINK);
    expect(size).toBe(matrix.length);
    expect(path).toMatch(/^(M\d+ \d+h\d+v1h-\d+z)+$/);
  });
});

describe("UPI donation card", () => {
  it("renders the QR from qr_text, never with an amount", () => {
    const block = sample("en", "full, amounts prefilled");
    renderBlock(block);
    const qr = screen.getByRole("img", { name: "QR code to pay Malay Online Classes by UPI" });
    expect(qr.closest("details")).not.toBeNull();
    const value = block.value as { upi: { qr_text: string } };
    expect(value.upi.qr_text).not.toContain("am=");
  });

  it("offers the generic pay link, hidden iOS app links and the copyable UPI ID", () => {
    const { container } = renderBlock(sample("en", "full"));
    const card = screen.getByTestId("upi-card");
    expect(card).toHaveAttribute("data-enhance", "upi");
    expect(screen.getByRole("link", { name: "Pay with UPI app" })).toHaveAttribute(
      "href",
      expect.stringMatching(/^upi:\/\/pay\?pa=sample@upi&/),
    );
    const ios = container.querySelector("[data-upi-ios]")!;
    expect(ios).toHaveAttribute("hidden");
    expect(
      within(ios as HTMLElement)
        .getAllByRole("link", { hidden: true })
        .map((a) => a.textContent),
    ).toEqual(["Pay with Google Pay", "Pay with PhonePe", "Pay with Paytm", "Other UPI app"]);
    const copy = container.querySelector('[data-enhance="copy"]')!;
    expect(copy.querySelector("code")).toHaveTextContent("sample@upi");
    expect(copy).toHaveAttribute("data-copied", "Copied");
    expect(screen.getByRole("link", { name: "I donated — tell us" })).toHaveAttribute("href", "/donate/tell-us");
  });

  it("shows amounts as hints when prefilling is off, and as pay links when on", () => {
    const { unmount } = renderBlock(sample("en", "full"));
    expect(screen.queryByRole("link", { name: "Pay ₹500" })).toBeNull();
    expect(screen.getByText("₹500")).toBeInTheDocument();
    expect(screen.getByText("Enter the amount in your UPI app.")).toBeInTheDocument();
    unmount();
    renderBlock(sample("en", "full, amounts prefilled"));
    expect(screen.getByRole("link", { name: "Pay ₹1,000" })).toHaveAttribute(
      "href",
      expect.stringMatching(/&am=1000\.00$/),
    );
  });

  it("renders nothing without a UPI ID, except a notice in CMS preview", () => {
    const block = sample("en", "full");
    const empty = { ...block, value: { ...block.value, upi: null } } as PageBlock;
    const { container, unmount } = renderBlock(empty);
    expect(container.querySelector("[data-testid=upi-card]")).toBeNull();
    expect(screen.queryByRole("note")).toBeNull();
    unmount();
    renderBlock(empty, "en", true);
    expect(screen.getByRole("note")).toHaveTextContent("Set the UPI ID in Site settings");
  });

  it("compact: no QR and no amounts; without a UPI ID only the Donate link", () => {
    const { unmount } = renderBlock(sample("en", "compact"));
    expect(screen.queryByRole("img")).toBeNull();
    expect(screen.queryByText("₹500")).toBeNull();
    expect(screen.getByRole("link", { name: "Pay with UPI app" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ways to give" })).toHaveAttribute("href", "/donate");
    // iOS (slice 016 FR-015): one button to /donate instead of the per-app list, so the strip stays small
    const ios = document.querySelector("[data-testid=upi-compact] [data-upi-ios]")!;
    expect(ios).toHaveAttribute("hidden");
    expect(
      within(ios as HTMLElement)
        .getAllByRole("link", { hidden: true })
        .map((a) => a.getAttribute("href")),
    ).toEqual(["/donate"]);
    unmount();
    renderBlock(sample("en", "compact, no UPI ID"));
    expect(screen.queryByRole("link", { name: "Pay with UPI app" })).toBeNull();
    expect(screen.getByRole("link", { name: "Ways to give" })).toBeInTheDocument();
  });

  it("labels are in Hindi on Hindi pages", () => {
    renderBlock(sample("hi", "full"), "hi");
    expect(screen.getByRole("link", { name: "UPI ऐप से भुगतान करें" })).toBeInTheDocument();
    expect(screen.getByText("UPI आईडी")).toBeInTheDocument();
  });
});
