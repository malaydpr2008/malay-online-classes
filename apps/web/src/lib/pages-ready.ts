/**
 * Holds pages back for the first seconds after a deploy (specs/022-telegram-events/research.md R10).
 *
 * Until `refreshOnStart` is done, `/blog` and `/donate` are the "not found" copies baked into the image. A
 * visitor then waits a moment instead of getting a 404, which search engines would believe. Instrumentation
 * and the proxy are separate bundles of one process, so the promise is shared through `globalThis`.
 */
const KEY = Symbol.for("moc.pages-ready");
const LONGEST_MS = 20_000; // then pages are served as they are: late is better than never

type Shared = { [KEY]?: Promise<void> };

export function holdPagesUntil(done: Promise<unknown>, longest = LONGEST_MS): void {
  const shared = globalThis as Shared;
  const open = () => {
    delete shared[KEY];
  };
  let timer: ReturnType<typeof setTimeout> | undefined;
  const late = new Promise<void>((resolve) => {
    timer = setTimeout(resolve, longest);
  });
  shared[KEY] = Promise.race([done, late]).then(open, open);
  void shared[KEY].then(() => clearTimeout(timer));
}

/** Nothing once the pages are ready: every later request costs one property read. */
export function pagesReady(): Promise<void> | undefined {
  return (globalThis as Shared)[KEY];
}
