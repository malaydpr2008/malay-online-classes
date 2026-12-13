// Slice 024: the institute service stays on its own pages (never in blocks, the shell or the CMS route).
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import en from "../../messages/en.json";
import { ROLES } from "@/lib/setu";

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.(ts|tsx)$/.test(name) ? [path] : [];
  });
}

const importersOf = (pattern: RegExp) =>
  files("src")
    .filter((path) => pattern.test(readFileSync(path, "utf8")))
    .map((path) => path.replaceAll("\\", "/"));

describe("Vidya Setu stays on its routes", () => {
  it("only its own pages import its components", () => {
    const importers = importersOf(/from "@\/components\/setu\//);
    expect(importers.length).toBeGreaterThan(0);
    expect(
      importers.filter(
        (path) =>
          !/^src\/app\/\[locale\]\/\(site\)\/institute\/(work|apply|invite|join|my|register|for-institutes|\[slug\])\//.test(
            path,
          ),
      ),
    ).toEqual([]);
  });

  it("only its components call its API", () => {
    const importers = importersOf(/from "@\/lib\/setu"/);
    // and the public check of a paper (slice 026), which asks its one address itself
    const allowed = (path: string) =>
      path.startsWith("src/components/setu/") || path === "src/components/check/CheckPaper.tsx";
    expect(importers.filter((path) => !allowed(path))).toEqual([]);
  });

  it("has a name and a hint for every role", () => {
    expect(Object.keys(en.setu.roles)).toEqual([...ROLES]);
    expect(Object.keys(en.setu.roleHints)).toEqual([...ROLES]);
  });
});
