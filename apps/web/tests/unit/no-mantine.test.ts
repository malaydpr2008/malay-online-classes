// Slice 016 FR-022 (contracts/mantine-measurement.md § Guard). ADR-0015 (2026-12-02) rejected Mantine for shadcn/ui on
// our tokens: this guard keeps Mantine from coming back by accident.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const WEB = join(__dirname, "../..");

function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return sourceFiles(path);
    return /\.(ts|tsx|mts|js|mjs|css)$/.test(name) ? [path] : [];
  });
}

describe("no Mantine in the web app", () => {
  it("package.json lists no @mantine/ package", () => {
    const pkg = JSON.parse(readFileSync(join(WEB, "package.json"), "utf8")) as Record<string, Record<string, string>>;
    const names = ["dependencies", "devDependencies", "peerDependencies", "optionalDependencies"].flatMap((field) =>
      Object.keys(pkg[field] ?? {}),
    );
    expect(names.filter((name) => name.startsWith("@mantine/"))).toEqual([]);
  });

  it("no source file imports @mantine/", () => {
    const importers = sourceFiles(join(WEB, "src")).filter((file) =>
      /(from\s+|import\s*\(?\s*|@import\s+)["']@mantine\//.test(readFileSync(file, "utf8")),
    );
    expect(importers).toEqual([]);
  });
});
