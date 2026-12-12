// 026a: an intro on a Vidya Setu or My account page is one short line, in both languages (owner, 2026-12-11).
import { describe, expect, it } from "vitest";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";

const LIMIT = 120;

function intros(tree: unknown, path: string): [string, string][] {
  if (typeof tree === "string") return /intro$/i.test(path) ? [[path, tree]] : [];
  if (!tree || typeof tree !== "object") return [];
  return Object.entries(tree).flatMap(([key, value]) => intros(value, path ? `${path}.${key}` : key));
}

describe("short intros", () => {
  for (const [language, messages] of [
    ["en", en],
    ["hi", hi],
  ] as const) {
    it(`no intro of Vidya Setu or My account is over ${LIMIT} letters (${language})`, () => {
      const found = intros({ setu: messages.setu, me: messages.me }, "");
      expect(found.length).toBeGreaterThan(10);
      expect(found.filter(([, text]) => [...text].length > LIMIT).map(([path]) => path)).toEqual([]);
    });
  }
});
