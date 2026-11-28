// Slice 016 contracts/ui.md § Hours formatter: one stored value, both languages (research R5).
import { describe, expect, it } from "vitest";
import { formatHours } from "@/lib/hours";

const WEEK = [1, 2, 3, 4, 5, 6, 7];

describe("formatHours", () => {
  it("English: whole hours and a range of days", () => {
    expect(formatHours({ opens: "10:00", closes: "20:00", days: [1, 2, 3, 4, 5, 6] }, "en", "Every day")).toBe(
      "10 am – 8 pm · Mon–Sat",
    );
  });

  it("Hindi: the time of day in words and Hindi weekday names", () => {
    expect(formatHours({ opens: "10:00", closes: "20:00", days: [1, 2, 3, 4, 5, 6] }, "hi", "हर दिन")).toBe(
      "सुबह 10 बजे – रात 8 बजे · सोम–शनि",
    );
  });

  it("gaps give a list of ranges and single days", () => {
    expect(formatHours({ opens: "10:00", closes: "20:00", days: [1, 2, 3, 5] }, "en", "Every day")).toBe(
      "10 am – 8 pm · Mon–Wed, Fri",
    );
    expect(formatHours({ opens: "10:00", closes: "20:00", days: [1, 3] }, "en", "Every day")).toBe(
      "10 am – 8 pm · Mon, Wed",
    );
    expect(formatHours({ opens: "10:00", closes: "20:00", days: [6, 7] }, "en", "Every day")).toBe(
      "10 am – 8 pm · Sat–Sun",
    );
  });

  it("all seven days use the every-day label", () => {
    expect(formatHours({ opens: "10:00", closes: "20:00", days: WEEK }, "en", "Every day")).toBe(
      "10 am – 8 pm · Every day",
    );
    expect(formatHours({ opens: "10:00", closes: "20:00", days: WEEK }, "hi", "हर दिन")).toBe(
      "सुबह 10 बजे – रात 8 बजे · हर दिन",
    );
  });

  it("no days gives the times only", () => {
    expect(formatHours({ opens: "10:00", closes: "20:00", days: [] }, "en", "Every day")).toBe("10 am – 8 pm");
  });

  it("minutes only when not on the hour", () => {
    expect(formatHours({ opens: "10:30", closes: "20:00", days: [] }, "en", "Every day")).toBe("10:30 am – 8 pm");
    expect(formatHours({ opens: "10:30", closes: "20:00", days: [] }, "hi", "हर दिन")).toBe(
      "सुबह 10:30 बजे – रात 8 बजे",
    );
  });

  it("days arrive in any order and are not repeated", () => {
    expect(formatHours({ opens: "09:00", closes: "13:00", days: [3, 1, 2, 2] }, "en", "Every day")).toBe(
      "9 am – 1 pm · Mon–Wed",
    );
  });
});
