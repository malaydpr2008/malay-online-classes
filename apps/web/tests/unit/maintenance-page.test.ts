// Slice 014 (FR-016, research R7): the router's 503 page works with the web app down, so it is static HTML
// outside next-intl. Both languages, no script, and AA contrast in light and dark.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lin = (c: number) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r!) + 0.7152 * lin(g!) + 0.0722 * lin(b!);
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}

const html = readFileSync(resolve(__dirname, "../../../../infra/docker/caddy/maintenance/index.html"), "utf8");

function palette(css: string): Record<string, string> {
  const vars: Record<string, string> = {};
  for (const [, name, value] of css.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) vars[name!] = value!;
  return vars;
}

const style = html.match(/<style>([\s\S]*?)<\/style>/)?.[1] ?? "";
const darkStart = style.indexOf("@media (prefers-color-scheme: dark)");
const light = palette(style.slice(0, darkStart));
const dark = palette(style.slice(darkStart, style.indexOf("* {", darkStart)));

describe("maintenance page", () => {
  it("has the English and Hindi messages in their own lang blocks", () => {
    expect(html).toMatch(/<section lang="en">[\s\S]*We'll be back shortly[\s\S]*Try again[\s\S]*<\/section>/);
    expect(html).toMatch(/<section lang="hi">[\s\S]*हम जल्द ही वापस आएँगे[\s\S]*फिर कोशिश करें[\s\S]*<\/section>/);
  });

  it("is self-contained: no script, no external file", () => {
    expect(html).not.toMatch(/<script/i);
    expect(html).not.toMatch(/(src|href)="https?:/i);
    expect(html).not.toMatch(/<link\s/i);
  });

  it.each([
    ["light", light],
    ["dark", dark],
  ])("meets AA contrast in the %s theme", (_name, p) => {
    expect(contrast(p.text!, p.surface!)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(p.muted!, p.surface!)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(p["on-accent"]!, p.accent!)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(p.text!, p.bg!)).toBeGreaterThanOrEqual(4.5);
  });
});
