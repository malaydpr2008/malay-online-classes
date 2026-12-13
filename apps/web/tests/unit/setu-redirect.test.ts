// Slice 026c: every old address of the institute service reaches its new one in one step
// (contracts/addresses.md § Old addresses). The proxy adds the query back.
import { describe, expect, it } from "vitest";
import { setuTarget } from "@/lib/setu-redirect";

const TABLE: [string, string][] = [
  ["/vidya-setu", "/institute/for-institutes"],
  ["/setu", "/institute/work"],
  ["/setu/apply", "/institute/apply"],
  ["/setu/apply/ravi", "/institute/apply/ravi"],
  ["/setu/invite/tok123", "/institute/invite/tok123"],
  ["/setu/join", "/institute/join"],
  ["/setu/join/AB12CD", "/institute/join/AB12CD"],
  ["/setu/my/12", "/institute/my/12"],
  ["/setu/ravi", "/institute/work/ravi"],
  ["/setu/ravi/students", "/institute/work/ravi/students"],
  ["/setu/ravi/students/7", "/institute/work/ravi/students/7"],
  ["/setu/ravi/documents/new", "/institute/work/ravi/documents/new"],
  ["/setu/ravi/batches/3", "/institute/work/ravi/batches/3"],
  ["/institutes/ravi", "/institute/ravi"],
  ["/institutes/shreeji", "/institute"],
];

describe("setuTarget", () => {
  it.each(TABLE)("%s → %s", (old, now) => {
    expect(setuTarget(old, "shreeji")).toBe(now);
  });

  it.each(TABLE)("keeps Hindi: /hi%s", (old, now) => {
    expect(setuTarget(`/hi${old}`, "shreeji")).toBe(`/hi${now}`);
  });

  it.each(TABLE)("drops a trailing slash first: %s/", (old, now) => {
    expect(setuTarget(`${old}/`, "shreeji")).toBe(now);
  });

  it("sends the centre's old page to its own slug when no centre is known", () => {
    expect(setuTarget("/institutes/shreeji", null)).toBe("/institute/shreeji");
  });

  it.each([
    "/setup",
    "/setu-x",
    "/institute/work",
    "/institute",
    "/institutes",
    "/vidya-setu/x",
    "/hi/institute/ravi",
    "/",
  ])("leaves %s alone", (path) => {
    expect(setuTarget(path, "shreeji")).toBeNull();
  });
});
