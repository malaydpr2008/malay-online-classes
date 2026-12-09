// The shell script's phone card (slice 019 research R1): shown only to a member whose session says `ask_phone`,
// never on /auth/* or /me/welcome; Add carries the page being read; Later records the choice and hides it.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ENHANCE_SCRIPT } from "../../src/components/shell/enhance-script";

const run = () => new Function(ENHANCE_SCRIPT)();
const settle = async () => {
  for (let i = 0; i < 3; i += 1) {
    await new Promise((done) => setTimeout(done, 20));
    await new Promise((done) => requestAnimationFrame(done));
  }
};

const CARD = `
  <div hidden data-phone-card>
    <a href="/me/welcome" data-phone-add>Add phone number</a>
    <button type="button" data-phone-later>Later</button>
  </div>`;

type Call = { url: string; init?: RequestInit };

function mockFetch(user: unknown) {
  const calls: Call[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      calls.push({ url, init });
      if (url.includes("/me/session/")) return new Response(JSON.stringify({ user }), { status: 200 });
      if (url.includes("/me/prompts/")) return new Response(null, { status: 204 });
      return new Response("{}", { status: 200 });
    }),
  );
  return calls;
}

function at(path: string) {
  window.history.replaceState(null, "", path);
}

const member = (askPhone: boolean) => ({ full_name: "M", email: "m@x.com", can_admin: false, ask_phone: askPhone });
const card = () => document.querySelector<HTMLElement>("[data-phone-card]")!;

beforeEach(() => {
  localStorage.clear();
  document.body.innerHTML = CARD;
  document.documentElement.removeAttribute("data-phone-card-open");
  document.cookie = "csrftoken=tok";
  at("/courses/algebra?x=1");
  vi.stubGlobal(
    "MutationObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
});
afterEach(async () => {
  await settle();
  vi.unstubAllGlobals();
  at("/");
});

describe("phone card", () => {
  it("stays hidden for a visitor and for a member who has a phone or chose Later", async () => {
    for (const user of [null, member(false)]) {
      document.body.innerHTML = CARD;
      mockFetch(user);
      run();
      await settle();
      expect(card().hidden).toBe(true);
      expect(document.documentElement.hasAttribute("data-phone-card-open")).toBe(false);
    }
  });

  it("shows for a member without a phone, with Add returning to the page being read", async () => {
    mockFetch(member(true));
    run();
    await settle();
    expect(card().hidden).toBe(false);
    expect(document.documentElement.hasAttribute("data-phone-card-open")).toBe(true);
    const add = document.querySelector<HTMLAnchorElement>("[data-phone-add]")!;
    expect(add.getAttribute("href")).toBe(`/me/welcome?next=${encodeURIComponent("/courses/algebra?x=1")}`);
  });

  it("keeps the Hindi address of the welcome page", async () => {
    document.body.innerHTML = CARD.replace('href="/me/welcome"', 'href="/hi/me/welcome"');
    at("/hi/blog/padhne-ki-aadat");
    mockFetch(member(true));
    run();
    await settle();
    const add = document.querySelector<HTMLAnchorElement>("[data-phone-add]")!;
    expect(add.getAttribute("href")).toBe(`/hi/me/welcome?next=${encodeURIComponent("/hi/blog/padhne-ki-aadat")}`);
  });

  it.each(["/auth/login", "/auth/signup", "/hi/auth/verify", "/me/welcome", "/hi/me/welcome"])(
    "never shows on %s",
    async (path) => {
      at(path);
      mockFetch(member(true));
      run();
      await settle();
      expect(card().hidden).toBe(true);
    },
  );

  it("Later records the choice once, with the CSRF token, and hides the card for good", async () => {
    const calls = mockFetch(member(true));
    run();
    await settle();
    document.querySelector<HTMLButtonElement>("[data-phone-later]")!.click();
    expect(card().hidden).toBe(true);
    await settle();
    const posts = calls.filter((call) => call.url === "/api/v1/me/prompts/");
    expect(posts).toHaveLength(1);
    expect(posts[0]!.init?.method).toBe("POST");
    expect(JSON.parse(String(posts[0]!.init?.body))).toEqual({ prompt: "phone_later" });
    expect((posts[0]!.init?.headers as Record<string, string>)["X-CSRFToken"]).toBe("tok");
    expect(document.documentElement.hasAttribute("data-phone-card-open")).toBe(false);
  });
});
