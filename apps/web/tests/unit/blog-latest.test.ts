import { describe, expect, it } from "vitest";
import { latestList } from "@/components/blog/latest";

const a = { key: "a" };
const b = { key: "b" };

describe("the blog's Latest articles list", () => {
  it("is hidden when the featured article is the only one (no 'No articles here yet' under it)", () => {
    expect(latestList({ home: true, featured: a, results: [a] })).toMatchObject({ cards: [], show: false });
  });

  it("lists the others without the featured article", () => {
    expect(latestList({ home: true, featured: a, results: [a, b] })).toMatchObject({ cards: [b], show: true });
  });

  it("shows the empty state when the blog has no article, without a link back to itself", () => {
    expect(latestList({ home: true, featured: null, results: [] })).toEqual({
      cards: [],
      show: true,
      emptyBack: false,
    });
  });

  it("keeps the link back to the blog on an empty category, tag or author page", () => {
    expect(latestList({ home: false, featured: null, results: [] })).toEqual({
      cards: [],
      show: true,
      emptyBack: true,
    });
  });
});
