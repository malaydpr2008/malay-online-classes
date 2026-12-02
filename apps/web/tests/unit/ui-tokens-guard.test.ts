// Slice 016a FR-001/FR-020 (research R4): colours come only from src/styles/tokens.css.
// Fails on colour literals and Tailwind palette or arbitrary colour classes anywhere else in src/.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const SRC = join(__dirname, "../../src");

const PATTERNS: RegExp[] = [
  /#[0-9a-fA-F]{3,8}\b(?![-\w])/g, // hex literal (not ids such as "#gallery-x": those continue with - or a word char)
  /\b(?:rgba?|hsla?|oklch)\(/g,
  /\b(?:bg|text|border|ring|fill|stroke|from|to|via|outline|decoration|shadow|backdrop:bg)-(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose|black|white)(?:-\d+)?(?:\/\d+)?\b/g,
  /-\[(?:#|rgb|hsl|oklch)/g,
];

/**
 * `file|match` → reason. Permanent exceptions only once 016a is done; entries tagged "016a: remove in USn" are
 * today's debt and must disappear in that story (T049 checks that none is left).
 */
const ALLOWED: Record<string, string> = {
  // browser UI colour (<meta name="theme-color">) must be a literal; it mirrors --moc-bg in light and dark
  "app/[locale]/layout.tsx|#fafaf7": "theme-color meta mirrors --moc-bg (light)",
  "app/[locale]/layout.tsx|#070e1f": "theme-color meta mirrors --moc-bg (dark)",
  // QR codes must stay black on white in every theme so phone cameras read them
  "blocks/UpiDonation.tsx|bg-white": "QR quiet zone",
  "blocks/UpiDonation.tsx|#fff": "QR background",
  "blocks/UpiDonation.tsx|#000": "QR modules",
  "components/account/TwoFactor.tsx|bg-white": "QR quiet zone",
  "components/account/TwoFactor.tsx|#000": "QR modules",
  // 016a debt: dialog backdrops and a hover tint move to the overlay token
  "blocks/AnnouncementBar.tsx|bg-black/5": "016a: remove in US2",
  "blocks/Gallery.tsx|backdrop:bg-black/80": "016a: remove in US2",
  "components/shell/MenuSheet.tsx|backdrop:bg-black/40": "016a: remove in US2",
  "components/engagement/ReportDialog.tsx|backdrop:bg-black/50": "016a: remove in US4",
  "components/search/client/SearchDialog.tsx|backdrop:bg-black/40": "016a: remove in US4",
  "components/sharing/ShareBar.tsx|backdrop:bg-black/50": "016a: remove in US4",
};

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return files(path);
    return /\.(ts|tsx|css)$/.test(name) ? [path] : [];
  });
}

function violations(): string[] {
  const found = new Set<string>();
  for (const path of files(SRC)) {
    const rel = relative(SRC, path).replaceAll("\\", "/");
    if (rel === "styles/tokens.css") continue;
    const text = readFileSync(path, "utf8");
    for (const pattern of PATTERNS) {
      for (const match of text.matchAll(pattern)) found.add(`${rel}|${match[0]}`);
    }
  }
  return [...found].sort();
}

describe("colours only from the design tokens", () => {
  const found = violations();

  it("no colour literal or palette class outside tokens.css", () => {
    expect(found.filter((key) => !(key in ALLOWED))).toEqual([]);
  });

  it("every allow-list entry is still needed", () => {
    expect(Object.keys(ALLOWED).filter((key) => !found.includes(key))).toEqual([]);
  });
});

export { ALLOWED as TOKEN_GUARD_ALLOWED };
