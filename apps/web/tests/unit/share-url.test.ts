// Slice 008 US2: share URLs and messages (FR-008, FR-009, FR-010, research R5).
import { describe, expect, it } from "vitest";
import { campaignOf, facebookHref, formatTime, shareText, shareUrl, whatsappHref } from "@/lib/sharing/url";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";

const COURSE = "https://example.org/courses/algebra-basics";

describe("shareUrl", () => {
  it.each(["whatsapp", "facebook", "copy", "native"] as const)("tags %s shares", (channel) => {
    const url = new URL(shareUrl(COURSE, channel, "courses/algebra-basics"));
    expect(url.pathname).toBe("/courses/algebra-basics");
    expect(Object.fromEntries(url.searchParams)).toEqual({
      utm_source: channel,
      utm_medium: "share",
      utm_campaign: "courses/algebra-basics",
    });
  });

  it("drops an existing query and adds the start time in whole seconds", () => {
    const url = new URL(shareUrl(`${COURSE}/variables?utm_source=x#notes`, "copy", "c", 754.9));
    expect(url.searchParams.get("t")).toBe("754");
    expect(url.searchParams.get("utm_source")).toBe("copy");
    expect(url.hash).toBe("");
  });

  it("keeps the Hindi path", () => {
    expect(shareUrl("https://example.org/hi/answers/q", "whatsapp", "answers/q")).toMatch(
      /^https:\/\/example\.org\/hi\/answers\/q\?/,
    );
  });
});

describe("campaign, messages and links", () => {
  it("uses the locale-less path", () => {
    expect(campaignOf("/courses/algebra-basics/variables")).toBe("courses/algebra-basics/variables");
    expect(campaignOf("/")).toBe("home");
  });

  it("fills the localized templates", () => {
    expect(shareText(en.share.textCourse, "Algebra", "U")).toBe("Algebra — free course by Malay Online Classes U");
    expect(shareText(hi.share.textQuestion, "भिन्न", "U")).toBe(
      "भिन्न — Malay Online Classes का निःशुल्क वीडियो उत्तर U",
    );
  });

  it("builds WhatsApp and Facebook links", () => {
    expect(whatsappHref("a b & c")).toBe("https://wa.me/?text=a%20b%20%26%20c");
    expect(facebookHref("https://x.org/a?b=1")).toBe(
      "https://www.facebook.com/sharer/sharer.php?u=https%3A%2F%2Fx.org%2Fa%3Fb%3D1",
    );
  });

  it("formats start times", () => {
    expect([formatTime(0), formatTime(754), formatTime(3723)]).toEqual(["0:00", "12:34", "1:02:03"]);
  });
});
