// Slice 016 FR-022 (contracts/mantine-measurement.md § Guard): Mantine is measured in a throwaway worktree only and
// never enters the web app until the Owner decides (ADR-0015). The adoption slice deletes this test.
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
