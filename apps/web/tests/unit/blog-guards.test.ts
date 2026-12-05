// Slice 018 (T022): blog code is server markup, kept out of the shell; one article card everywhere.
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.(ts|tsx)$/.test(name) ? [path] : [];
  });
}

const rel = (path: string) => path.replaceAll("\\", "/");

describe("blog guards", () => {
  it("blog components are server components", () => {
    const client = files("src/components/blog").filter((path) =>
      /^\s*["']use client["']/m.test(readFileSync(path, "utf8")),
    );
    expect(client).toEqual([]);
  });

  it("the shell never imports blog code", () => {
    const offenders = files("src/components/shell")
      .filter((path) => /from ["'](@\/components\/blog\/|@\/lib\/blog)/.test(readFileSync(path, "utf8")))
      .map(rel);
    expect(offenders).toEqual([]);
  });

  it("blocks use only the article card and list", () => {
    const offenders = files("src/blocks")
      .filter((path) =>
        /from ["']@\/components\/blog\/(?!ArticleCard["']|ArticleList["'])/.test(readFileSync(path, "utf8")),
      )
      .map(rel);
    expect(offenders).toEqual([]);
  });

  it("only ArticleCard renders the article card", () => {
    const owners = files("src")
      .filter((path) => readFileSync(path, "utf8").includes('data-ui="article-card"'))
      .map(rel);
    expect(owners).toEqual(["src/components/blog/ArticleCard.tsx"]);
  });
});
