/**
 * The site's one inline script (rendered once per page load by the shell, research 003a R1).
 *
 * Before first paint it applies the theme (localStorage `theme`, or the system preference), the lesson
 * reader's text size and hides dismissed announcements (an injected style, so there is no layout shift).
 * Then it enhances server-rendered HTML marked with `data-enhance`, on the initial page and on content
 * React inserts later (client-side navigation), so blocks need no client components and no script tags
 * of their own (client components in CMS blocks land in the home bundle, 002 research R16):
 * - `tabs`     WAI-ARIA tabs: `[data-tablist]` (hidden until upgraded) of `button[data-tab=panelId]`,
 *              panels `#panelId[data-tab-panel]`, `data-tab-count`; `[data-tab-title]` hidden once upgraded.
 *              A tab bar that isn't displayed (the reader's mobile-only tabs on desktop) is left alone.
 * - `copy`     code copy button `[data-copy]` (hidden until wired), status `[data-status]`, text `data-copied`.
 * - `catalog`  GET filter form: applies on change (loads the same URL the Apply button would).
 * - `dismiss`  announcement bar with `data-dismiss-key`: its `[data-dismiss]` button hides it for good.
 * - `video`    poster link with `data-video-src` / `data-video-title`: replaced by the player on click.
 * Gallery lightbox `[data-step]` buttons (delegated) close the open image before opening the next one.
 * It also asks once per page load who is signed in: `window.mocSession` (005 research R2).
 * Without JavaScript all of these remain working HTML. Elements it changes carry suppressHydrationWarning.
 */
const SOURCE = function enhance() {
  const doc = document;
  const html = doc.documentElement;
  const store = {
    get(key: string): string | null {
      try {
        return localStorage.getItem(key);
      } catch {
        return null;
      }
    },
    set(key: string, value: string) {
      try {
        localStorage.setItem(key, value);
      } catch {
        // private mode: not remembered
      }
    },
  };

  // ── before first paint ────────────────────────────────────────────────────────────────
  const media = typeof matchMedia === "function" ? matchMedia("(prefers-color-scheme: dark)") : null;
  const applyTheme = () => {
    const chosen = store.get("theme");
    const theme = chosen === "light" || chosen === "dark" ? chosen : media?.matches ? "dark" : "light";
    html.classList.remove("light", "dark");
    html.classList.add(theme);
    html.style.colorScheme = theme;
  };
  applyTheme();
  media?.addEventListener("change", applyTheme);
  addEventListener("storage", (event) => {
    if (event.key === "theme") applyTheme();
  });
  (window as unknown as { mocTheme: () => void }).mocTheme = applyTheme;

  const size = store.get("moc-reader-size");
  if (size === "sm" || size === "lg") html.dataset.readerSize = size;

  const hidden: string[] = [];
  try {
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i) ?? "";
      if (key.startsWith("moc-announcement:")) {
        hidden.push(`#announcement-${key.slice(17).replace(/[^\w-]/g, "-")}`);
      }
    }
  } catch {
    // storage unavailable
  }
  if (hidden.length) {
    const style = doc.createElement("style");
    style.textContent = `${hidden.join(",")}{display:none!important}`;
    doc.head.appendChild(style);
  }

  // ── session (one request per page load; sign-in and sign-out reload the page) ─────────
  const session: Promise<unknown> = fetch("/api/v1/me/session/", { credentials: "include" })
    .then((response) => (response.ok ? response.json() : null))
    .then((body) => body?.user ?? null)
    .catch(() => null);
  (window as unknown as { mocSession: Promise<unknown> }).mocSession = session;

  // ── enhancements ──────────────────────────────────────────────────────────────────────
  const done = new WeakSet<Element>();

  const tabs = (box: HTMLElement): boolean => {
    const list = box.querySelector<HTMLElement>("[data-tablist]");
    const buttons = list ? Array.from(list.querySelectorAll<HTMLButtonElement>("[data-tab]")) : [];
    const panels = buttons.map((b) => doc.getElementById(b.dataset.tab ?? ""));
    if (!list || buttons.length !== Number(box.dataset.tabCount) || panels.some((p) => !p)) return false;
    list.hidden = false;
    if (getComputedStyle(list).display === "none") {
      list.hidden = true;
      return true;
    }
    list.setAttribute("role", "tablist");
    box.querySelectorAll<HTMLElement>("[data-tab-title]").forEach((title) => (title.hidden = true));
    const select = (index: number, focus: boolean) => {
      buttons.forEach((button, i) => {
        const on = i === index;
        button.setAttribute("aria-selected", String(on));
        button.tabIndex = on ? 0 : -1;
        panels[i]?.toggleAttribute("data-inactive", !on);
      });
      if (focus) buttons[index]?.focus();
    };
    buttons.forEach((button, i) => {
      const panel = panels[i] as HTMLElement;
      button.setAttribute("role", "tab");
      button.id ||= `${button.dataset.tab}-tab`;
      button.setAttribute("aria-controls", panel.id);
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", button.id);
      panel.tabIndex = 0;
      button.addEventListener("click", () => select(i, false));
      button.addEventListener("keydown", (event) => {
        const last = buttons.length - 1;
        const next = { ArrowRight: i === last ? 0 : i + 1, ArrowLeft: i === 0 ? last : i - 1, Home: 0, End: last }[
          event.key
        ];
        if (next !== undefined) {
          event.preventDefault();
          select(next, true);
        }
      });
    });
    select(0, false);
    return true;
  };

  const copy = (figure: HTMLElement): boolean => {
    const button = figure.querySelector<HTMLButtonElement>("[data-copy]");
    const code = figure.querySelector("code");
    const status = figure.querySelector("[data-status]");
    if (!button || !code) return false;
    if (!navigator.clipboard) return true;
    button.hidden = false;
    button.addEventListener("click", () => {
      void navigator.clipboard.writeText(code.textContent ?? "").then(() => {
        if (!status) return;
        status.textContent = figure.dataset.copied ?? "";
        setTimeout(() => (status.textContent = ""), 2000);
      });
    });
    return true;
  };

  const catalog = (form: HTMLFormElement): boolean => {
    form.addEventListener("change", () => {
      const query = new URLSearchParams();
      new FormData(form).forEach((value, key) => {
        if (typeof value === "string" && value && !(key === "sort" && value === "recommended"))
          query.append(key, value);
      });
      const search = query.toString();
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- plain inline script, no router here
      location.assign(`${form.getAttribute("action")}${search ? `?${search}` : ""}#catalog-results`);
    });
    return true;
  };

  const dismiss = (bar: HTMLElement): boolean => {
    const button = bar.querySelector<HTMLButtonElement>("[data-dismiss]");
    if (!button) return false;
    button.hidden = false;
    button.addEventListener("click", () => {
      bar.hidden = true;
      store.set(`moc-announcement:${bar.dataset.dismissKey}`, "1");
    });
    return true;
  };

  const video = (link: HTMLElement): boolean => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      const frame = doc.createElement("iframe");
      frame.src = link.dataset.videoSrc ?? "";
      frame.title = link.dataset.videoTitle ?? "";
      frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
      frame.allowFullscreen = true;
      frame.className = "aspect-video w-full rounded-xl";
      link.replaceWith(frame);
      frame.focus();
    });
    return true;
  };

  doc.addEventListener("click", (event) => {
    const button = (event.target as Element | null)?.closest?.("[data-step]");
    const current = button?.closest<HTMLElement>("[popover]");
    const target = doc.getElementById(button?.getAttribute("popovertarget") ?? "");
    if (!current || !target) return;
    event.preventDefault();
    current.hidePopover();
    target.showPopover();
    target.querySelector<HTMLElement>("[data-step=next]")?.focus();
  });

  const handlers: Record<string, (element: HTMLElement) => boolean> = {
    tabs,
    copy,
    catalog: (element) => catalog(element as HTMLFormElement),
    dismiss,
    video,
  };

  const run = () => {
    doc.querySelectorAll<HTMLElement>("[data-enhance]").forEach((element) => {
      const handler = handlers[element.dataset.enhance ?? ""];
      // incomplete while the parser is still inside it: retried on the next pass
      if (handler && !done.has(element) && handler(element)) done.add(element);
    });
  };

  let queued = false;
  const schedule = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      run();
    });
  };
  new MutationObserver(schedule).observe(html, { childList: true, subtree: true });
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", run);
  run();
};

/** The script text (an IIFE), passed to the shell as a prop so it ships in the HTML, not in a JS chunk. */
export const ENHANCE_SCRIPT = `(${SOURCE.toString()
  .split("\n")
  .map((line) => line.trim())
  .filter((line) => line && !line.startsWith("//"))
  .join("\n")})()`;
