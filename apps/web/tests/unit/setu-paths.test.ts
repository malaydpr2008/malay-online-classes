// Slice 026c: the institute service's addresses live under /institute (contracts/addresses.md), the same pairs as
// apps/api/setu/tests/test_addresses.py; and no file but the redirect table writes an old one.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";
import { institutePaths as paths } from "@/lib/setu-paths";

describe("institutePaths", () => {
  it("follows the contract", () => {
    expect(paths.work()).toBe("/institute/work");
    expect(paths.work("ravi")).toBe("/institute/work/ravi");
    expect(paths.work("ravi", "people")).toBe("/institute/work/ravi/people");
    expect(paths.work("ravi", "/documents/new")).toBe("/institute/work/ravi/documents/new");
    expect(paths.public("ravi")).toBe("/institute/ravi");
    expect(paths.public("shreeji", true)).toBe("/institute");
    expect(paths.register()).toBe("/institute/register");
    expect(paths.join()).toBe("/institute/join");
    expect(paths.join("AB12CD")).toBe("/institute/join/AB12CD");
    expect(paths.invite("tok")).toBe("/institute/invite/tok");
    expect(paths.apply()).toBe("/institute/apply");
    expect(paths.apply("ravi")).toBe("/institute/apply/ravi");
    expect(paths.my(12)).toBe("/institute/my/12");
    expect(paths.forInstitutes()).toBe("/institute/for-institutes");
  });
});

const SRC = join(__dirname, "../../src");
// The redirect table is the one place that names the old addresses.
const ALLOWED = new Set(["lib/setu-redirect.ts", "app/robots.ts"]);
const OLD = /(?<![\w-])\/(?:setu|institutes|vidya-setu)(?=[/"'`?]|$)/;

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.(ts|tsx)$/.test(name) ? [path] : [];
  });
}

describe("old addresses", () => {
  it("are written nowhere but in the redirect table", () => {
    const found: string[] = [];
    for (const path of files(SRC)) {
      const name = relative(SRC, path).replaceAll("\\", "/");
      if (ALLOWED.has(name)) continue;
      readFileSync(path, "utf8")
        .split("\n")
        .forEach((line, index) => {
          if (OLD.test(line)) found.push(`${name}:${index + 1}: ${line.trim()}`);
        });
    }
    expect(found).toEqual([]);
  });
});
