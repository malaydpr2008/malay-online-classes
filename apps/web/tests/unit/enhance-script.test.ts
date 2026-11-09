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

describe("upi (slice 009)", () => {
  const card = `
    <div data-enhance="upi">
      <div data-upi-generic><a href="upi://pay?pa=a@b">Pay</a></div>
      <ul data-upi-ios hidden><li><a href="gpay://upi/pay?pa=a@b">Google Pay</a></li></ul>
      <a data-keep-utm href="/donate/tell-us">I donated</a>
    </div>`;
  const userAgent = (value: string, platform = "Linux armv8l", touchPoints = 5) => {
    const set = (name: string, v: unknown) => Object.defineProperty(navigator, name, { value: v, configurable: true });
    set("userAgent", value);
    set("platform", platform);
    set("maxTouchPoints", touchPoints);
  };
  const lists = () => ({
    generic: document.querySelector<HTMLElement>("[data-upi-generic]")!,
    ios: document.querySelector<HTMLElement>("[data-upi-ios]")!,
  });

  afterEach(() => {
    history.replaceState(null, "", "/");
    for (const name of ["userAgent", "platform", "maxTouchPoints"]) Reflect.deleteProperty(navigator, name);
  });

  it("shows the per-app list on an iPhone", () => {
    userAgent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15", "iPhone");
    document.body.innerHTML = card;
    run();
    expect(lists().generic.hidden).toBe(true);
    expect(lists().ios.hidden).toBe(false);
  });

  it("treats iPadOS (desktop user agent with touch) as iOS", () => {
    userAgent("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15", "MacIntel", 5);
    document.body.innerHTML = card;
    run();
    expect(lists().ios.hidden).toBe(false);
  });

  it("leaves Android and desktops on the generic button", () => {
    userAgent("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/131 Mobile");
    document.body.innerHTML = card;
    run();
    expect(lists().generic.hidden).toBe(false);
    expect(lists().ios.hidden).toBe(true);
    userAgent("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", "MacIntel", 0);
    document.body.innerHTML = card;
    run();
    expect(lists().ios.hidden).toBe(true);
  });

  it("keeps only the page's utm_* values on the I-donated link", () => {
    userAgent("Mozilla/5.0 (Linux; Android 14)");
    history.replaceState(null, "", "/donate?utm_source=whatsapp&utm_campaign=donate&ref=x&utm_term=y");
    document.body.innerHTML = card;
    run();
    expect(document.querySelector("a[data-keep-utm]")!.getAttribute("href")).toBe(
      "/donate/tell-us?utm_source=whatsapp&utm_campaign=donate",
    );
  });
});

describe("search shortcut (slice 010)", () => {
  it("clicks the header search link on / and Ctrl+K, never while typing or with the dialog open", () => {
    document.body.innerHTML = `<a href="/search" data-search-trigger data-enhance="search">Search</a><input id="f" />`;
    const link = document.querySelector<HTMLAnchorElement>("a")!;
    const click = vi.fn((event: Event) => event.preventDefault());
    link.addEventListener("click", click);
    run();
    document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
    expect(click).toHaveBeenCalledTimes(1);
    document.getElementById("f")!.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
    expect(click).toHaveBeenCalledTimes(1);
    document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "k", ctrlKey: true, bubbles: true }));
    expect(click).toHaveBeenCalledTimes(2);
    document.body.insertAdjacentHTML("beforeend", "<dialog open data-search-dialog></dialog>");
    document.body.dispatchEvent(new KeyboardEvent("keydown", { key: "/", bubbles: true }));
    expect(click).toHaveBeenCalledTimes(2);
  });
});

describe("catalog search (slice 010)", () => {
  it("swaps the results in place after a pause, keeping only the newest answer", async () => {
    vi.useFakeTimers();
    document.body.innerHTML = `<form data-enhance="catalog" action="/courses"><input name="q" id="q" /></form>
      <div data-catalog-swap="results">old</div>`;
    const html = (word: string) => `<div data-catalog-swap="results">${word}</div>`;
    // earlier tests' script instances still observe the page, so answer by query, not by call order
    const stale: ((value: Response) => void)[] = [];
    const release = (value: Response) => stale.forEach((resolve) => resolve(value.clone()));
    const fetchMock = vi.fn((url: string) => {
      if (url.endsWith("q=pyt")) return new Promise<Response>((resolve) => stale.push(resolve));
      if (url.endsWith("q=python")) return Promise.resolve(new Response(html("python results")));
      return Promise.resolve(new Response('{"user":null}'));
    });
    vi.stubGlobal("fetch", fetchMock);
    const replace = vi.spyOn(history, "replaceState");
    run();
    const input = document.getElementById("q") as HTMLInputElement;
    input.value = "pyt";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    await vi.advanceTimersByTimeAsync(400);
    input.value = "python";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    await vi.advanceTimersByTimeAsync(400);
    release(new Response(html("stale")));
    await vi.runAllTimersAsync();
    expect(fetchMock).toHaveBeenCalledWith("/courses?q=python", { credentials: "same-origin" });
    expect(document.querySelector("[data-catalog-swap]")!.textContent).toBe("python results");
    expect(replace).toHaveBeenLastCalledWith(null, "", "/courses?q=python");
    input.dispatchEvent(new Event("change", { bubbles: true })); // typing never reloads the page
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });
});
