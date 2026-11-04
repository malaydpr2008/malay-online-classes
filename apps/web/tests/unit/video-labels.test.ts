import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { fmt, VIDEO_PLACEHOLDERS } from "@/components/video/labels";

// read the raw JSON: the app imports precompiled messages
const raw = (locale: string) =>
  JSON.parse(readFileSync(join(__dirname, `../../messages/${locale}.json`), "utf8")).video as Record<string, string>;

describe("video labels", () => {
  it.each(["en", "hi"])("VIDEO_PLACEHOLDERS matches messages/%s.json", (locale) => {
    for (const [key, template] of Object.entries(raw(locale))) {
      const names = Array.from(template.matchAll(/\{(\w+)\}/g), (match) => match[1]).sort();
      const listed = [...(VIDEO_PLACEHOLDERS[key as keyof typeof VIDEO_PLACEHOLDERS] ?? [])].sort();
      expect(listed, `video.${key}`).toEqual(names);
    }
  });

  it("fmt fills placeholders and leaves unknown ones", () => {
    expect(fmt("{label}, at {time}", { label: "Intro", time: "0:00" })).toBe("Intro, at 0:00");
    expect(fmt("{a} {b}", { a: 1 })).toBe("1 {b}");
  });
});
