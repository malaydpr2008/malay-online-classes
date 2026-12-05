import { describe, expect, it } from "vitest";
import { blogPageOneTarget } from "@/lib/blog-redirect";

describe("blogPageOneTarget", () => {
  it("sends page 1 to the blog in each language", () => {
    expect(blogPageOneTarget("/blog/page/1")).toBe("/blog");
    expect(blogPageOneTarget("/blog/page/01/")).toBe("/blog");
    expect(blogPageOneTarget("/hi/blog/page/1")).toBe("/hi/blog");
  });

  it("leaves every other path alone", () => {
    for (const path of ["/blog", "/blog/page/2", "/blog/page/10", "/blog/category/maths/page/1", "/en/blog/page/1x"]) {
      expect(blogPageOneTarget(path)).toBeNull();
    }
  });
});
