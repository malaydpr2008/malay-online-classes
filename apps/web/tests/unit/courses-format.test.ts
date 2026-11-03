// Slice 003: duration and file-size formatting.
import { createTranslator } from "next-intl";
import { describe, expect, it } from "vitest";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";
import { formatDuration, formatFileSize } from "../../src/components/courses/format";

describe("formatDuration", () => {
  const tEn = createTranslator({ locale: "en", messages: en, namespace: "duration" });
  const tHi = createTranslator({ locale: "hi", messages: hi, namespace: "duration" });

  it("formats minutes, hours and both", () => {
    expect(formatDuration(tEn, 0)).toBe("1 min");
    expect(formatDuration(tEn, 45)).toBe("45 min");
    expect(formatDuration(tEn, 120)).toBe("2 h");
    expect(formatDuration(tEn, 80)).toBe("1 h 20 min");
  });

  it("uses Hindi units", () => {
    expect(formatDuration(tHi, 80)).toBe("1 घंटे 20 मिनट");
  });
});

describe("formatFileSize", () => {
  it("picks a unit", () => {
    expect(formatFileSize(900, "en")).toBe("900 B");
    expect(formatFileSize(320 * 1024, "en")).toBe("320 KB");
    expect(formatFileSize(2.4 * 1024 * 1024, "en")).toBe("2.4 MB");
  });
});
