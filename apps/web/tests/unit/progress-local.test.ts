import { beforeEach, describe, expect, it } from "vitest";
import { LOCAL_LIMIT, localCourse, localReport, localResume, localSetComplete } from "@/lib/progress/local";

const KEY = "moc-progress";

beforeEach(() => localStorage.clear());

describe("device store (FR-015)", () => {
  it("position follows the latest report, percent only rises, completion comes from the current report", () => {
    localReport("a", "c", 50, 50, 90);
    const entry = localReport("a", "c", 10, 10, 90);
    expect(entry).toMatchObject({ position: 10, percent: 50, completed_at: null });
    expect(localReport("a", "c", 95, 95, 90).completed_at).not.toBeNull();
  });

  it("completion sticks, and undo resets the percent", () => {
    const done = localReport("a", "c", 95, 95, 90);
    expect(localReport("a", "c", 1, 1, 90).completed_at).toBe(done.completed_at);
    expect(localSetComplete("a", "c", false)).toMatchObject({ completed_at: null, percent: 0 });
  });

  it("a lesson with no threshold completes only by Mark complete", () => {
    expect(localReport("a", "c", 100, 100, null).completed_at).toBeNull();
    expect(localSetComplete("a", "c", true).completed_at).not.toBeNull();
  });

  it("lists one course only", () => {
    localReport("a", "c1", 1, 1, 90);
    localReport("b", "c2", 1, 1, 90);
    expect(Object.keys(localCourse("c1"))).toEqual(["a"]);
  });

  it("drops the oldest entries past the limit", () => {
    const lessons = Object.fromEntries(
      Array.from({ length: LOCAL_LIMIT }, (_, i) => [
        `l${i}`,
        {
          course: "c",
          position: 0,
          percent: 0,
          completed_at: null,
          touched_at: new Date(2026, 0, 1, 0, 0, i).toISOString(),
        },
      ]),
    );
    localStorage.setItem(KEY, JSON.stringify({ v: 1, lessons }));
    localReport("new", "c", 1, 1, 90);
    const stored = Object.keys(localCourse("c"));
    expect(stored).toHaveLength(LOCAL_LIMIT);
    expect(stored).toContain("new");
    expect(stored).not.toContain("l0");
  });

  it("survives corrupt or foreign data", () => {
    localStorage.setItem(KEY, "{not json");
    expect(localCourse("c")).toEqual({});
    localStorage.setItem(KEY, JSON.stringify({ v: 9, lessons: {} }));
    expect(localCourse("c")).toEqual({});
    expect(localReport("a", "c", 1, 1, 90).position).toBe(1);
  });
});

describe("localResume (FR-012)", () => {
  const entry = (touched: number, done = false) => ({
    course: "c",
    position: 1,
    percent: 1,
    completed_at: done ? "2026-01-01T00:00:00Z" : null,
    touched_at: new Date(2026, 0, 1, 0, touched).toISOString(),
  });

  it("nothing touched", () => {
    expect(localResume(["a", "b"], {})).toBeNull();
  });

  it("the last touched lesson", () => {
    expect(localResume(["a", "b"], { a: entry(5), b: entry(1) })).toBe("a");
  });

  it("the next unfinished after a completed last lesson", () => {
    expect(localResume(["a", "b", "c"], { a: entry(5, true), b: entry(1, true) })).toBe("c");
  });

  it("the first lesson when nothing is left after it", () => {
    expect(localResume(["a", "b"], { b: entry(5, true) })).toBe("a");
  });
});
