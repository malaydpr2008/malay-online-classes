/** Runs once when the server starts (Next.js `instrumentation`). */
export async function register(): Promise<void> {
  if (process.env.NEXT_RUNTIME !== "nodejs" || process.env.NODE_ENV !== "production") return;
  const { refreshOnStart } = await import("@/lib/refresh-on-start");
  const { holdPagesUntil } = await import("@/lib/pages-ready");
  holdPagesUntil(refreshOnStart()); // not awaited: the refresh needs this server to be listening
}
