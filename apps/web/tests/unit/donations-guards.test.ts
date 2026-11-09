// Slice 009: the "I donated" island stays on /donate/tell-us (never in blocks, the shell or the CMS route).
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

describe("donation code stays on its route", () => {
  it("only /donate/tell-us imports the form island", () => {
    expect(importersOf(/from "@\/components\/donations\/client\//)).toEqual([
      "src/app/[locale]/(site)/donate/tell-us/page.tsx",
    ]);
  });

  it("only the island calls the donations API", () => {
    expect(importersOf(/from "@\/lib\/donations"/)).toEqual(["src/components/donations/client/TellUsForm.tsx"]);
  });
});
