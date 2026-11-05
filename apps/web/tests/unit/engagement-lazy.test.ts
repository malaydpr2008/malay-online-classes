import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { relativeDate } from "@/components/engagement/relative-date";

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.tsx?$/.test(name) ? [path] : [];
  });
}

describe("the discussion stays out of first-load JS (006 research R2)", () => {
  it("is imported statically by nothing outside the engagement folder", () => {
    const offenders = files("src")
      .filter((path) => !path.replaceAll("\\", "/").includes("components/engagement/"))
      .filter((path) => /from ".*engagement\/(Discussion|CommentItem|CommentForm)"/.test(readFileSync(path, "utf8")));
    expect(offenders).toEqual([]);
  });

  it("is reached only through a dynamic import in the loader", () => {
    const loader = readFileSync("src/components/engagement/DiscussionLoader.tsx", "utf8");
    expect(loader).toContain('import("./Discussion")');
    expect(loader).not.toMatch(/^import \{[^}]*\} from "\.\/Discussion"/m);
  });
});

describe("relativeDate", () => {
  const now = Date.parse("2026-11-05T12:00:00Z");
  it("speaks both languages", () => {
    expect(relativeDate("2026-11-05T09:00:00Z", "en", now)).toBe("3 hours ago");
    expect(relativeDate("2026-11-05T09:00:00Z", "hi", now)).toContain("3");
    expect(relativeDate("2026-11-05T11:59:50Z", "en", now)).toBe("this minute");
  });
});
