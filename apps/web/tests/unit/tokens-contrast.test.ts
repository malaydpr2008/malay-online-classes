// WCAG 2.2 AA contrast for the design tokens in both themes (FR-014, research R10).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(join(__dirname, "../../src/styles/tokens.css"), "utf8");

function block(selector: string): Record<string, string> {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = css.match(new RegExp(`(^|\\n)${escaped}\\s*\\{([^}]*)\\}`));
  if (!match?.[2]) throw new Error(`token block ${selector} not found`);
  const vars: Record<string, string> = {};
  for (const [, name, value] of match[2].matchAll(/--moc-([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) {
    vars[name!] = value!;
  }
  return vars;
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lin = (c: number) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r!) + 0.7152 * lin(g!) + 0.0722 * lin(b!);
}

export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}

// [foreground, background, minimum ratio]
const PAIRS: [string, string, number][] = [
  ["text", "bg", 4.5],
  ["text", "surface", 4.5],
  ["text", "surface-2", 4.5],
  ["text-muted", "bg", 4.5],
  ["text-muted", "surface", 4.5],
  ["on-primary", "primary", 4.5],
  ["on-accent", "accent", 4.5],
  ["primary", "bg", 3],
  ["success", "bg", 3],
  ["danger", "bg", 3],
  ["focus", "bg", 3],
  // CMS block themes: muted (surface-2) and accent (accent-soft) backgrounds
  ["text-muted", "surface-2", 4.5],
  ["text", "accent-soft", 4.5],
  ["text-muted", "accent-soft", 4.5],
  // slice 016a kit (research R3): alerts and badges (status text on its soft background, page text on it too),
  // status icons and borders on surfaces, field borders and focus rings (WCAG 1.4.11, 3:1)
  ...(["success", "warning", "danger", "info"] as const).flatMap((status): [string, string, number][] => [
    [status, `${status}-soft`, 4.5],
    ["text", `${status}-soft`, 4.5],
    ["text-muted", `${status}-soft`, 4.5],
    [status, "surface", 3],
    [status, "bg", 3],
  ]),
  ["border-strong", "bg", 3],
  ["border-strong", "surface", 3],
  ["ring", "bg", 3],
  ["ring", "surface", 3],
];

describe.each([
  ["light", ":root"],
  ["dark", ".dark"],
  ["block brand", ".block-brand"],
  ["block dark", ".block-dark"],
])("%s theme", (_name, selector) => {
  const tokens = block(selector);

  it.each(PAIRS)("%s on %s meets %s:1", (fg, bg, min) => {
    expect(tokens[fg], `--moc-${fg} missing`).toBeDefined();
    expect(tokens[bg], `--moc-${bg} missing`).toBeDefined();
    expect(contrast(tokens[fg]!, tokens[bg]!)).toBeGreaterThanOrEqual(min);
  });
});

// code block (slice 003): its own panel in light and dark, whatever the block theme
const CODE_TOKENS = ["text", "k", "s", "c", "n", "o", "f", "v", "t", "p"];
describe.each([
  ["light", ":root"],
  ["dark", ".dark"],
])("%s code panel", (_name, selector) => {
  const tokens = block(selector);
  it.each(
    CODE_TOKENS.flatMap((token) => [
      [token, "code-bg"],
      [token, "code-line"],
    ]),
  )("code-%s on %s meets 4.5:1", (token, background) => {
    expect(contrast(tokens[`code-${token}`]!, tokens[background!]!)).toBeGreaterThanOrEqual(4.5);
  });
});

// video player chrome (slice 004): text and controls on the dark player in every theme
describe("video player", () => {
  const tokens = block(":root");
  it.each([
    ["video-text", 4.5],
    ["video-muted", 4.5],
    ["video-accent", 3],
    ["video-track", 3],
  ] as const)("%s on video-bg meets %s:1", (token, min) => {
    expect(contrast(tokens[token]!, tokens["video-bg"]!)).toBeGreaterThanOrEqual(min);
  });
});

describe("contrast()", () => {
  it("matches the WCAG reference values", () => {
    expect(contrast("#000000", "#ffffff")).toBeCloseTo(21, 1);
    expect(contrast("#777777", "#ffffff")).toBeCloseTo(4.48, 1);
  });
});
