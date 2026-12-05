// Slice 008: the share sheet stays on the five content routes (FR-012, research R4).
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

describe("share code stays on content routes", () => {
  it("only ShareBar imports the client island", () => {
    expect(importersOf(/from "(@\/components\/sharing\/client\/|\.\/client\/)/)).toEqual([
      "src/components/sharing/ShareBar.tsx",
    ]);
  });

  it("only the course, masterclass, lesson, path, Question and article pages render ShareBar", () => {
    expect(importersOf(/from "@\/components\/sharing\/ShareBar"/)).toEqual([
      "src/app/[locale]/(site)/answers/[question]/page.tsx",
      "src/app/[locale]/(site)/blog/[article]/page.tsx",
      "src/app/[locale]/(site)/courses/[course]/[lesson]/page.tsx",
      "src/app/[locale]/(site)/courses/[course]/page.tsx",
      "src/app/[locale]/(site)/masterclass/[course]/page.tsx",
      "src/app/[locale]/(site)/paths/[path]/page.tsx",
    ]);
  });
});
