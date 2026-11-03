// The shell script (003a R1): theme before paint, dismissed announcements, tabs, catalog auto-apply,
// and enhancement of content inserted later (client-side navigation).
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ENHANCE_SCRIPT } from "../../src/components/shell/enhance-script";

const run = () => new Function(ENHANCE_SCRIPT)();
const frame = () => new Promise((resolve) => requestAnimationFrame(() => resolve(null)));

beforeEach(() => {
  localStorage.clear();
  document.documentElement.className = "";
  delete document.documentElement.dataset.readerSize;
  document.head.innerHTML = "";
  document.body.innerHTML = "";
});
afterEach(() => vi.restoreAllMocks());

describe("before first paint", () => {
  it("applies the stored theme, else light without a dark system preference", () => {
    run();
    expect(document.documentElement.classList.contains("light")).toBe(true);
    localStorage.setItem("theme", "dark");
    run();
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(document.documentElement.classList.contains("light")).toBe(false);
  });

  it("applies the reader size and hides dismissed announcements with a style", () => {
    localStorage.setItem("moc-reader-size", "lg");
    localStorage.setItem("moc-announcement:abc:1", "1");
    run();
    expect(document.documentElement.dataset.readerSize).toBe("lg");
    expect(document.head.querySelector("style")?.textContent).toBe("#announcement-abc-1{display:none!important}");
  });
});

describe("enhancements", () => {
  const tabs = `
    <div id="t" data-enhance="tabs" data-tab-count="2">
      <div data-tablist hidden><button data-tab="a">A</button><button data-tab="b">B</button></div>
      <section id="a" data-tab-panel><h3 data-tab-title>A</h3>one</section>
      <section id="b" data-tab-panel><h3 data-tab-title>B</h3>two</section>
    </div>`;

  it("upgrades tabs to the ARIA pattern with keyboard support", () => {
    document.body.innerHTML = tabs;
    run();
    const [a, b] = [...document.querySelectorAll<HTMLElement>("[data-tab]")];
    expect(document.querySelector<HTMLElement>("[data-tablist]")!.getAttribute("role")).toBe("tablist");
    expect(a!.getAttribute("aria-selected")).toBe("true");
    expect(document.getElementById("b")!.hasAttribute("data-inactive")).toBe(true);
    expect(document.querySelector<HTMLElement>("[data-tab-title]")!.hidden).toBe(true);
    a!.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight" }));
    expect(b!.getAttribute("aria-selected")).toBe("true");
    expect(document.activeElement).toBe(b);
    a!.dispatchEvent(new KeyboardEvent("keydown", { key: "End" }));
    expect(b!.tabIndex).toBe(0);
  });

  it("waits for incomplete tabs (still being parsed) and enhances them later", async () => {
    document.body.innerHTML = tabs.replace('data-tab-count="2"', 'data-tab-count="3"');
    run();
    expect(document.querySelector("[data-tablist]")!.getAttribute("role")).toBeNull();
    const box = document.getElementById("t")!;
    box.dataset.tabCount = "2";
    box.append(document.createElement("span")); // a mutation, like the parser adding nodes
    await frame();
    expect(document.querySelector("[data-tablist]")!.getAttribute("role")).toBe("tablist");
  });

  it("enhances content inserted later (client-side navigation)", async () => {
    run();
    document.body.insertAdjacentHTML("beforeend", tabs);
    await frame();
    expect(document.querySelectorAll('[role="tab"]')).toHaveLength(2);
  });

  it("applies catalog filters on change, skipping the default sort", () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { ...window.location, assign });
    document.body.innerHTML = `<form data-enhance="catalog" action="/hi/courses">
      <select name="sort"><option value="recommended" selected>R</option></select>
      <input type="checkbox" name="format" value="text" checked></form>`;
    run();
    document.querySelector("form")!.dispatchEvent(new Event("change"));
    expect(assign).toHaveBeenCalledWith("/hi/courses?format=text#catalog-results");
    vi.unstubAllGlobals();
  });

  it("dismisses an announcement and remembers it", () => {
    document.body.innerHTML = `<div id="announcement-k" data-enhance="dismiss" data-dismiss-key="k"><button data-dismiss hidden>x</button></div>`;
    run();
    const button = document.querySelector<HTMLButtonElement>("[data-dismiss]")!;
    expect(button.hidden).toBe(false);
    button.click();
    expect(document.getElementById("announcement-k")!.hidden).toBe(true);
    expect(localStorage.getItem("moc-announcement:k")).toBe("1");
  });
});
