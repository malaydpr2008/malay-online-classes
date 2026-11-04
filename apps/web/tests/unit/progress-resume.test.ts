import { describe, expect, it, vi } from "vitest";

vi.mock("@/lib/progress/store", () => ({ useProgress: () => ({ ready: false, lessons: {} }) }));

import { resumePoint } from "@/components/progress/ResumeNotice";

describe("resumePoint (FR-011)", () => {
  it("resumes a video from the saved position", () => {
    expect(resumePoint(120, false, 600)).toBe(120);
  });

  it("starts from the beginning when completed", () => {
    expect(resumePoint(120, true, 600)).toBeNull();
  });

  it("starts from the beginning within the last 5%", () => {
    expect(resumePoint(569, false, 600)).toBe(569);
    expect(resumePoint(570, false, 600)).toBeNull();
  });

  it("starts from the beginning past the end of a replaced, shorter video", () => {
    expect(resumePoint(500, false, 300)).toBeNull();
  });

  it("ignores a position too small to matter", () => {
    expect(resumePoint(4, false, 600)).toBeNull();
  });

  it("treats an article's position as depth out of 100", () => {
    expect(resumePoint(50, false, null)).toBe(50);
    expect(resumePoint(96, false, null)).toBeNull();
  });
});
