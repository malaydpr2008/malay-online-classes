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
 * - `catalog`  GET filter form: applies on change (loads the same URL the Apply button would). Typing in its
 *              `q` field (010) fetches that URL after a pause and swaps `[data-catalog-swap]` regions in place.
 * - `dismiss`  announcement bar with `data-dismiss-key`: its `[data-dismiss]` button hides it for good.
 * - `video`    poster link with `data-video-src` / `data-video-title`: replaced by the player on click.
 * - `continue-learning`  a signed-in Learner's row: filled from `[data-continue-prototype]`, then shown.
 * - `upi`      UPI donation card (009 research R3): on iOS, swaps `[data-upi-generic]` for the per-app list
 *              `[data-upi-ios]`; copies the page's `utm_*` onto `a[data-keep-utm]`. No API calls.
 * - `search`   the header's search link (010 research R1): `/` outside text fields, or Ctrl/⌘+K, clicks it, so
 *              the keyboard opens the same dialog (a client navigation to /search). Bound once per page load.
 * Gallery lightbox `[data-step]` buttons (delegated) close the open image before opening the next one.
 * It also asks once per page load who is signed in: `window.mocSession` (005 research R2). When that is a
 * user and the device holds a Visitor's progress (`moc-progress`), it first merges it (research R6): this
 * is the one point every sign-in method passes through, and a failure simply retries on the next page.
 * Course cards (`data-course-key`) get a signed-in Learner's progress ring. Visitors cost nothing further.
 * Staff who may open the admin (`can_admin`, 018b) get the "Admin workspace" item cloned from the hidden
 * `[data-staff-menu]` into the avatar menu, and the floating `[data-staff-edit]` pill when the API says they
 * may edit the page marked `[data-edit-page]` (one request per page id). Nobody else gets a request or a change.
 * Members without a phone who never chose Later (`ask_phone`, slice 019) get the hidden `[data-phone-card]` shown
 * (not on `/auth/*` or `/me/welcome`); Add links to `/me/welcome?next=<this page>`, Later records the choice and
 * hides it for good.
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

  // a returning Learner's "Continue learning" row keeps its space (005 research R9)
  let rowSpace: HTMLStyleElement | null = null;
  if (store.get("moc-continue")) {
    rowSpace = doc.createElement("style");
    rowSpace.textContent =
      '.continue-frame:has([data-enhance="continue-learning"][hidden]){display:block!important}[data-enhance="continue-learning"][hidden]{display:block!important;visibility:hidden}';
    doc.head.appendChild(rowSpace);
  }

  // ── session (one request per page load; sign-in and sign-out reload the page) ─────────
  const forget = (key: string) => {
    try {
      localStorage.removeItem(key);
    } catch {
      // storage unavailable
    }
  };
  const csrfToken = () => doc.cookie.match(/(?:^|; )csrftoken=([^;]*)/)?.[1] ?? "";
  const post = (path: string, body: unknown) =>
    (csrfToken() ? Promise.resolve() : fetch("/_allauth/browser/v1/config", { credentials: "include" })).then(() =>
      fetch(path, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
        body: JSON.stringify(body),
      }),
    );
  const mergeProgress = (): Promise<unknown> => {
    const raw = store.get("moc-progress");
    if (!raw) return Promise.resolve();
    let lessons: Record<string, Record<string, unknown>>;
    try {
      lessons = JSON.parse(raw).lessons ?? {};
    } catch {
      forget("moc-progress");
      return Promise.resolve();
    }
    const entries = Object.entries(lessons).map(([lesson_key, entry]) => ({ lesson_key, ...entry }));
    return post("/api/v1/me/progress/merge/", { entries })
      .then((response) => {
        // a 400 means this data can never be merged; anything else may work on the next page
        if (response.ok || response.status === 400) forget("moc-progress");
      })
      .catch(() => null);
  };
  // After the page has loaded: an API call during parsing takes one of the browser's six connections
  // and queues the LCP image behind the script chunks (+570 ms on the catalog, 005 CI).
  const pageLoaded = new Promise<void>((resolve) => {
    if (doc.readyState === "complete") resolve();
    else {
      addEventListener("load", () => resolve(), { once: true });
      setTimeout(resolve, 3000);
    }
  });
  const session: Promise<unknown> = pageLoaded
    .then(() => fetch("/api/v1/me/session/", { credentials: "include" }))
    .then((response) => (response.ok ? response.json() : null))
    .then((body) => body?.user ?? null)
    .catch(() => null)
    .then((user) => (user ? mergeProgress().then(() => user) : user));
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

  let swaps = 0;
  const catalog = (form: HTMLFormElement): boolean => {
    const address = () => {
      const query = new URLSearchParams();
      new FormData(form).forEach((value, key) => {
        if (typeof value === "string" && value && !(key === "sort" && value === "recommended"))
          query.append(key, value);
      });
      const search = query.toString();
      return `${form.getAttribute("action")}${search ? `?${search}` : ""}`;
    };
    form.addEventListener("change", (event) => {
      if ((event.target as HTMLInputElement).name === "q") return; // typed words: swapped below
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- plain inline script, no router here
      location.assign(`${address()}#catalog-results`);
    });
    // typed search words (010 research R9): after a pause, load the same address and swap the results and
    // filter regions in place, so the field keeps focus; only the newest answer is used
    let timer = 0;
    form.addEventListener("input", (event) => {
      const field = event.target as HTMLInputElement;
      if (field.name !== "q") return;
      const words = field.value.trim();
      if (words.length === 1) return;
      clearTimeout(timer);
      timer = window.setTimeout(() => {
        const url = address();
        const mine = ++swaps;
        fetch(url, { credentials: "same-origin" })
          .then((response) => (response.ok ? response.text() : Promise.reject(response.status)))
          .then((text) => {
            if (mine !== swaps) return;
            const next = new DOMParser().parseFromString(text, "text/html");
            doc.querySelectorAll<HTMLElement>("[data-catalog-swap]").forEach((region) => {
              const fresh = next.querySelector(`[data-catalog-swap="${region.dataset.catalogSwap}"]`);
              if (fresh) region.innerHTML = fresh.innerHTML;
            });
            history.replaceState(history.state, "", url);
          })
          .catch(() => null);
      }, 350);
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

  const upi = (card: HTMLElement): boolean => {
    const nav = navigator;
    const ios = /iP(hone|od|ad)/.test(nav.userAgent) || (nav.platform === "MacIntel" && nav.maxTouchPoints > 1);
    const generic = card.querySelector<HTMLElement>("[data-upi-generic]");
    const apps = card.querySelector<HTMLElement>("[data-upi-ios]");
    if (ios && generic && apps) {
      generic.hidden = true;
      apps.hidden = false;
    }
    const params = new URLSearchParams(location.search);
    card.querySelectorAll<HTMLAnchorElement>("a[data-keep-utm]").forEach((link) => {
      const url = new URL(link.href, location.href);
      ["utm_source", "utm_medium", "utm_campaign"].forEach((key) => {
        const value = params.get(key);
        if (value) url.searchParams.set(key, value);
      });
      link.href = url.pathname + url.search;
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

  let searchKeys = false;
  const search = (): boolean => {
    if (searchKeys) return true;
    searchKeys = true;
    doc.addEventListener("keydown", (event) => {
      if (event.defaultPrevented || event.altKey || event.isComposing) return;
      const target = event.target as HTMLElement | null;
      const typing = target?.closest?.("input, textarea, select, [contenteditable]:not([contenteditable=false])");
      const slash = event.key === "/" && !event.ctrlKey && !event.metaKey && !typing;
      const shortcut = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k";
      if (!slash && !shortcut) return;
      if (doc.querySelector("dialog[open][data-search-dialog]")) return;
      const link = doc.querySelector<HTMLElement>("[data-search-trigger]");
      if (!link) return;
      event.preventDefault();
      link.click();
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

  const lang = html.lang || "en";
  const prefix = lang === "en" ? "" : `/${lang}`;
  const fromApi = (path: string) =>
    fetch(path, { credentials: "include" }).then((response) => (response.ok ? response.json() : []));
  const fill = (template: string | undefined, name: string, value: unknown) =>
    (template ?? "").replace(`{${name}}`, String(value));

  const continueLearning = (box: HTMLElement): boolean => {
    const card = box.querySelector("[data-continue-prototype] li");
    const list = box.querySelector("[data-continue-list]");
    if (!card || !list) return false;
    void session
      .then((user) => (user ? fromApi(`/api/v1/me/learning/continue/?locale=${lang}`) : []))
      .catch(() => [])
      .then(
        (
          rows: {
            course: { title: string; path: string; cover: { src: string } | null };
            progress: { percent: number; resume: { title: string; path: string } | null };
          }[],
        ) => {
          rows.forEach(({ course, progress }) => {
            const item = card.cloneNode(true) as HTMLElement;
            const slot = <T extends HTMLElement>(name: string) => item.querySelector<T>(`[data-slot=${name}]`) as T;
            slot<HTMLAnchorElement>("link").href = `${prefix}${progress.resume?.path ?? course.path}`;
            slot<HTMLImageElement>("cover").src = course.cover?.src ?? "";
            slot("title").textContent = course.title;
            slot("next").textContent = fill(box.dataset.nextLabel, "lesson", progress.resume?.title ?? "");
            slot("percent").textContent = fill(box.dataset.progressLabel, "percent", progress.percent);
            slot("bar").style.width = `${progress.percent}%`;
            list.append(item);
          });
          if (rows.length) {
            box.hidden = false;
            store.set("moc-continue", "1");
          } else {
            forget("moc-continue");
          }
          rowSpace?.remove();
        },
      );
    return true;
  };

  // ── progress rings ────────────────────────────────────────────────────────────────────
  const ringed = new WeakSet<Element>();
  let signedIn = false;
  const rings = () => {
    const cards = Array.from(doc.querySelectorAll<HTMLElement>("[data-course-key]")).filter(
      (card) => !ringed.has(card),
    );
    cards.forEach((card) => ringed.add(card));
    for (let start = 0; start < cards.length; start += 48) {
      const batch = cards.slice(start, start + 48);
      const keys = batch.map((card) => card.dataset.courseKey).join(",");
      void fromApi(`/api/v1/me/progress/courses/?keys=${keys}`)
        .then((rows: { course_key: string; percent: number }[]) => {
          rows.forEach((row) => {
            batch
              .filter((card) => card.dataset.courseKey === row.course_key)
              .forEach((card) => {
                const ring = doc.createElement("span");
                ring.className = "progress-ring";
                ring.setAttribute("role", "img");
                ring.setAttribute("aria-label", fill(card.dataset.progressLabel, "percent", row.percent));
                ring.style.setProperty("--progress", `${row.percent}%`);
                card.firstElementChild?.append(ring);
              });
          });
        })
        .catch(() => null);
    }
  };

  // ── staff links (018b research R2): only for people who may open the admin ──────────────
  let admin = false;
  let editId = "";
  const editLinks = new Map<string, Promise<string | null>>();
  const staff = () => {
    const menu = doc.getElementById("account-menu");
    const item = doc.querySelector("[data-staff-menu] [data-staff-link]");
    if (menu && item && !menu.querySelector("[data-staff-link]")) {
      menu.insertBefore(item.cloneNode(true), menu.lastElementChild);
    }
    const box = doc.querySelector<HTMLElement>("[data-staff-edit]");
    const link = box?.querySelector<HTMLAnchorElement>("[data-staff-edit-link]");
    const id = doc.querySelector<HTMLElement>("[data-edit-page]")?.dataset.editPage ?? "";
    if (!box || !link || id === editId) return;
    editId = id;
    box.hidden = true;
    if (!id) return;
    if (!editLinks.has(id)) {
      editLinks.set(
        id,
        fetch(`/api/v1/me/pages/${id}/edit-link/`, { credentials: "include" })
          .then((response) => (response.ok ? response.json() : null))
          .then((body: { edit_url?: string } | null) => body?.edit_url ?? null)
          .catch(() => null),
      );
    }
    void editLinks.get(id)?.then((url) => {
      if (!url || editId !== id) return;
      link.href = url;
      box.hidden = false;
    });
  };

  // ── phone card (019 research R1): members without a phone who never chose Later ─────────
  let askPhone = false;
  const phoneCard = () => {
    const box = doc.querySelector<HTMLElement>("[data-phone-card]");
    const add = box?.querySelector<HTMLAnchorElement>("[data-phone-add]");
    const later = box?.querySelector<HTMLButtonElement>("[data-phone-later]");
    if (!box || !add || !later) return;
    const path = location.pathname.replace(/^\/hi(?=\/|$)/, "") || "/";
    const show = askPhone && !path.startsWith("/auth/") && path !== "/me/welcome";
    if (show) {
      add.href = `${add.pathname}?next=${encodeURIComponent(location.pathname + location.search)}`;
      later.onclick = () => {
        askPhone = false;
        box.hidden = true;
        html.removeAttribute("data-phone-card-open");
        void post("/api/v1/me/prompts/", { prompt: "phone_later" }).catch(() => null);
      };
    }
    if (box.hidden === show) {
      box.hidden = !show;
      if (show) html.setAttribute("data-phone-card-open", "");
      else html.removeAttribute("data-phone-card-open");
    }
  };

  const handlers: Record<string, (element: HTMLElement) => boolean> = {
    "continue-learning": continueLearning,
    tabs,
    copy,
    catalog: (element) => catalog(element as HTMLFormElement),
    dismiss,
    upi,
    video,
    search,
  };

  const run = () => {
    doc.querySelectorAll<HTMLElement>("[data-enhance]").forEach((element) => {
      const handler = handlers[element.dataset.enhance ?? ""];
      // incomplete while the parser is still inside it: retried on the next pass
      if (handler && !done.has(element) && handler(element)) done.add(element);
    });
    if (signedIn) rings();
    if (admin) staff();
    if (signedIn) phoneCard();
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
  void session.then((user) => {
    signedIn = Boolean(user);
    admin = Boolean((user as { can_admin?: boolean } | null)?.can_admin);
    askPhone = Boolean((user as { ask_phone?: boolean } | null)?.ask_phone);
    if (signedIn) schedule();
  });
  if (doc.readyState === "loading") doc.addEventListener("DOMContentLoaded", run);
  run();
};

/** The script text (an IIFE), passed to the shell as a prop so it ships in the HTML, not in a JS chunk. */
export const ENHANCE_SCRIPT = `(${SOURCE.toString()
  .split("\n")
  .map((line) => line.trim())
  .filter((line) => line && !line.startsWith("//"))
  .join("\n")})()`;
