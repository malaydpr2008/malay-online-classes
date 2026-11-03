// Slice 003: duration and file-size formatting, the tabs script (research R10).
import { createTranslator } from "next-intl";
import { describe, expect, it } from "vitest";
import en from "../../messages/en.json";
import hi from "../../messages/hi.json";
import { tabsScript } from "../../src/blocks/tabs-script";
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

describe("tabsScript", () => {
  function render() {
    document.body.innerHTML = `
      <div id="t">
        <div data-tablist hidden><button data-tab="a">A</button><button data-tab="b">B</button></div>
        <section id="a" data-tab-panel><h3 data-tab-title>A</h3>one</section>
        <section id="b" data-tab-panel><h3 data-tab-title>B</h3>two</section>
      </div>`;
    new Function(tabsScript("t"))();
    const one = (selector: string) => document.querySelector<HTMLElement>(selector)!;
    return {
      list: one("[data-tablist]"),
      tabA: one('[data-tab="a"]'),
      tabB: one('[data-tab="b"]'),
      panelA: one("#a"),
      panelB: one("#b"),
    };
  }

  it("upgrades to ARIA tabs with the first one selected", () => {
    const { list, tabA, tabB, panelA, panelB } = render();
    expect(list.hidden).toBe(false);
    expect(list.getAttribute("role")).toBe("tablist");
    expect([tabA, tabB].map((tab) => tab.getAttribute("aria-selected"))).toEqual(["true", "false"]);
    expect(panelA.hasAttribute("data-inactive")).toBe(false);
    expect(panelB.hasAttribute("data-inactive")).toBe(true);
    expect(panelB.getAttribute("aria-labelledby")).toBe(tabB.id);
    expect(document.querySelector<HTMLElement>("[data-tab-title]")!.hidden).toBe(true);
  });

  it("follows the keyboard pattern (arrows wrap, Home, End)", () => {
    const { tabA, tabB, panelA } = render();
    tabA.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight" }));
    expect(tabB.getAttribute("aria-selected")).toBe("true");
    expect(document.activeElement).toBe(tabB);
    expect(panelA.hasAttribute("data-inactive")).toBe(true);
    tabB.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight" }));
    expect(tabA.getAttribute("aria-selected")).toBe("true");
    tabA.dispatchEvent(new KeyboardEvent("keydown", { key: "End" }));
    expect(tabB.tabIndex).toBe(0);
    expect(tabA.tabIndex).toBe(-1);
  });
});
