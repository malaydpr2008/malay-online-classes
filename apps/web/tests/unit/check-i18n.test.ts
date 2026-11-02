import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
// @ts-expect-error — plain ESM script without type declarations
import { checkDir, diffKeys, flattenKeys } from "../../../../scripts/check-i18n.mjs";

function writeMessages(en: object, hi: object): string {
  const dir = mkdtempSync(join(tmpdir(), "i18n-"));
  writeFileSync(join(dir, "en.json"), JSON.stringify(en));
  writeFileSync(join(dir, "hi.json"), JSON.stringify(hi));
  return dir;
}

describe("check-i18n", () => {
  it("flattens nested keys", () => {
    expect(flattenKeys({ a: { b: "x", c: { d: "y" } }, e: "z" })).toEqual(["a.b", "a.c.d", "e"]);
  });

  it("reports missing and extra keys", () => {
    expect(diffKeys({ a: "1", b: { c: "2" } }, { a: "1", x: "3" })).toEqual({
      missing: ["b.c"],
      extra: ["x"],
    });
  });

  it("passes when key sets match", () => {
    expect(checkDir(writeMessages({ nav: { home: "Home" } }, { nav: { home: "होम" } }))).toEqual([]);
  });

  it("fails naming the key when hi is missing one", () => {
    const problems = checkDir(writeMessages({ nav: { home: "Home", donate: "Donate" } }, { nav: { home: "होम" } }));
    expect(problems).toEqual(['hi.json is missing "nav.donate"']);
  });

  it("the real message files are in sync", () => {
    expect(checkDir(join(__dirname, "../../messages"))).toEqual([]);
  });
});
