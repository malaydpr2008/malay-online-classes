// Slice 010: the search dialog's code stays on the search routes (research R1, FR-011).
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.(ts|tsx)$/.test(name) ? [path] : [];
  });
}

function importersOf(pattern: RegExp): string[] {
  return files("src")
    .filter((path) => pattern.test(readFileSync(path, "utf8")))
    .map((path) => path.replaceAll("\\", "/"))
    .sort();
}

describe("search code stays on the search routes", () => {
  it("only the search page and the intercepted dialog import the client components", () => {
    expect(importersOf(/from "@\/components\/search\/client\//)).toEqual([
      "src/app/[locale]/(site)/@modal/(.)search/page.tsx",
      "src/app/[locale]/(site)/search/page.tsx",
    ]);
  });

  it("only search components and the search page use the search API wrapper", () => {
    const users = importersOf(/from "@\/lib\/search\//);
    expect(
      users.every(
        (path) => path.startsWith("src/components/search/") || path.startsWith("src/app/[locale]/(site)/search/"),
      ),
    ).toBe(true);
  });

  it("the shell only links to /search, without prefetching", () => {
    const header = readFileSync("src/components/shell/Header.tsx", "utf8");
    expect(header).toMatch(/href="\/search"\s+prefetch=\{false\}/);
  });
});
