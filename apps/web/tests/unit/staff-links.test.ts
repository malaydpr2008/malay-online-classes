// The shell script's staff links (018b research R2, contracts/web.md).
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ENHANCE_SCRIPT } from "../../src/components/shell/enhance-script";

const run = () => new Function(ENHANCE_SCRIPT)();
const settle = async () => {
  for (let i = 0; i < 3; i += 1) {
    await new Promise((done) => setTimeout(done, 20));
    await new Promise((done) => requestAnimationFrame(done));
  }
};

const SHELL = `
  <div id="account-menu"><p>Asha</p><a href="/me">My account</a><button>Sign out</button></div>
  <template data-staff-menu><a href="/cms-admin/" data-staff-link>Admin workspace</a></template>
  <div hidden data-staff-edit><a href="/cms-admin/" data-staff-edit-link>Edit this page</a></div>`;

function mockFetch(user: unknown, edit: (id: string) => Response) {
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      calls.push(url);
      if (url.includes("/me/session/")) return new Response(JSON.stringify({ user }), { status: 200 });
      const id = /\/me\/pages\/(\d+)\/edit-link\//.exec(url)?.[1];
      if (id) return edit(id);
      return new Response("[]", { status: 200 });
    }),
  );
  return calls;
}

const ok = (id: string) => new Response(JSON.stringify({ edit_url: `/cms-admin/pages/${id}/edit/` }), { status: 200 });
const notFound = () => new Response(JSON.stringify({ detail: "Not found." }), { status: 404 });

beforeEach(() => {
  localStorage.clear();
  document.body.innerHTML = "";
  document.documentElement.lang = "en";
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
});

describe("staff links", () => {
  it("do nothing for a visitor or a Learner: no request, no change", async () => {
    for (const user of [null, { full_name: "L", email: "l@x.com", can_admin: false }]) {
      document.body.innerHTML = `${SHELL}<span hidden data-edit-page="12"></span>`;
      const calls = mockFetch(user, ok);
      run();
      await settle();
      expect(calls.filter((url) => url.includes("edit-link"))).toEqual([]);
      expect(document.querySelector("#account-menu [data-staff-link]")).toBeNull();
      expect(document.querySelector<HTMLElement>("[data-staff-edit]")?.hidden).toBe(true);
    }
  });

  it("add the menu item once, before Sign out, and show the pill when the page may be edited", async () => {
    document.body.innerHTML = `${SHELL}<span hidden data-edit-page="12"></span>`;
    const calls = mockFetch({ full_name: "A", email: "a@x.com", can_admin: true }, ok);
    run();
    await settle();
    const menu = document.getElementById("account-menu")!;
    expect(menu.querySelectorAll("[data-staff-link]")).toHaveLength(1);
    expect(menu.lastElementChild?.textContent).toBe("Sign out");
    expect(menu.lastElementChild?.previousElementSibling?.textContent).toBe("Admin workspace");
    const box = document.querySelector<HTMLElement>("[data-staff-edit]")!;
    expect(box.hidden).toBe(false);
    expect(box.querySelector("a")?.getAttribute("href")).toBe("/cms-admin/pages/12/edit/");
    expect(calls.filter((url) => url.includes("edit-link"))).toEqual(["/api/v1/me/pages/12/edit-link/"]);
  });

  it("keep the pill hidden when the API refuses, and on a page without a mark", async () => {
    document.body.innerHTML = `${SHELL}<span hidden data-edit-page="7"></span>`;
    mockFetch({ full_name: "W", email: "w@x.com", can_admin: true }, notFound);
    run();
    await settle();
    expect(document.querySelector<HTMLElement>("[data-staff-edit]")?.hidden).toBe(true);
    expect(document.querySelector("#account-menu [data-staff-link]")).not.toBeNull();

    document.body.innerHTML = SHELL;
    const calls = mockFetch({ full_name: "A", email: "a@x.com", can_admin: true }, ok);
    run();
    await settle();
    expect(document.querySelector<HTMLElement>("[data-staff-edit]")?.hidden).toBe(true);
    expect(calls.filter((url) => url.includes("edit-link"))).toEqual([]);
  });
});
