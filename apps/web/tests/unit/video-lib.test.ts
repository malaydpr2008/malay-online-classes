import { describe, expect, it } from "vitest";
import { formatClock, parseStartTime } from "@/lib/video/time";
import { cueAt, parseCues, parseThumbnails } from "@/lib/video/vtt";

describe("parseStartTime (?t= links, US2-8)", () => {
  it.each([
    ["95", 95],
    ["95.7", 95],
    ["1m35s", 95],
    ["1h2m3s", 3723],
    ["2m", 120],
    ["45s", 45],
    ["1:35", 95],
    ["1:02:03", 3723],
    ["1M35S", 95],
  ])("%s → %d", (value, seconds) => {
    expect(parseStartTime(value)).toBe(seconds);
  });

  it.each(["", "abc", "1:75", "-5", "1m-2s", null, undefined])("rejects %s", (value) => {
    expect(parseStartTime(value)).toBeNull();
  });
});

describe("formatClock", () => {
  it("shows hours only when needed", () => {
    expect(formatClock(0)).toBe("0:00");
    expect(formatClock(65.9)).toBe("1:05");
    expect(formatClock(3723)).toBe("1:02:03");
    expect(formatClock(65, true)).toBe("0:01:05");
    expect(formatClock(Number.NaN)).toBe("0:00");
  });
});

const VTT = `WEBVTT\r\n\r\n00:00:01.000 --> 00:00:04.000 align:start\r\nHello <b>there</b>\r\nsecond line\r\n\r\n01:00:00.500 --> 01:00:02.000\r\nलेट\r\n`;

describe("vtt", () => {
  it("reads cues", () => {
    expect(parseCues(VTT)).toEqual([
      { start: 1, end: 4, text: "Hello there\nsecond line" },
      { start: 3600.5, end: 3602, text: "लेट" },
    ]);
  });

  it("reads sprite thumbnails relative to the vtt", () => {
    const text = "WEBVTT\n\n00:00:00.000 --> 00:00:05.000\nthumbs_001.jpg#xywh=160,0,160,90\n";
    expect(parseThumbnails(text, "/media/videos/tok/thumbnails.vtt")).toEqual([
      { start: 0, end: 5, url: "/media/videos/tok/thumbs_001.jpg", x: 160, y: 0, w: 160, h: 90 },
    ]);
  });

  it("finds the active cue", () => {
    const cues = parseCues(VTT);
    expect(cueAt(cues, 2)?.text).toContain("Hello");
    expect(cueAt(cues, 10)).toBeNull();
    expect(cueAt(cues, 3601)?.text).toBe("लेट");
  });
});
