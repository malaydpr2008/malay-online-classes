// Slice 026c (owner, 2026-12-13; ADR-0020): the institute service is Shreeji Tutorials. People never read
// "Vidya Setu" again, in either language. Code comments may name the old name only as "formerly Vidya Setu".
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const WEB = join(__dirname, "../..");
const OLD = [/vidya\s*setu/i, /विद्या\s*सेतु/];
const HISTORY = /formerly Vidya Setu/g;

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : [path];
  });
}

function offending(path: string): string[] {
  return readFileSync(path, "utf8")
    .split("\n")
    .flatMap((line, index) => {
      const text = line.replace(HISTORY, "");
      return OLD.some((pattern) => pattern.test(text)) ? [`${relative(WEB, path)}:${index + 1}: ${line.trim()}`] : [];
    });
}

describe("the old name", () => {
  it.each(["en", "hi"])("is in no message (%s)", (language) => {
    expect(offending(join(WEB, `messages/${language}.json`))).toEqual([]);
  });

  it("is in no source file", () => {
    expect(files(join(WEB, "src")).flatMap(offending)).toEqual([]);
  });

  it("does not catch words that only look alike", () => {
    expect(OLD.some((pattern) => pattern.test("विद्यार्थी और विद्यालय"))).toBe(false);
  });
});
