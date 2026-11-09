/**
 * Recent searches, kept only on this device (slice 010, FR-013, research R12): at most 5, newest first,
 * clearable. Storage can be missing or blocked (private windows), so every access is guarded.
 */
export const RECENT_KEY = "moc-recent-searches";
export const RECENT_MAX = 5;

function storage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function readRecent(): string[] {
  try {
    const raw = storage()?.getItem(RECENT_KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed)
      ? parsed.filter((item): item is string => typeof item === "string").slice(0, RECENT_MAX)
      : [];
  } catch {
    return [];
  }
}

export function remember(query: string): string[] {
  const text = query.trim().replace(/\s+/g, " ").slice(0, 200);
  if (text.length < 2) return readRecent();
  const next = [text, ...readRecent().filter((item) => item.toLowerCase() !== text.toLowerCase())].slice(0, RECENT_MAX);
  try {
    storage()?.setItem(RECENT_KEY, JSON.stringify(next));
  } catch {
    // full or blocked: recent searches are a convenience
  }
  return next;
}

export function clearRecent(): void {
  try {
    storage()?.removeItem(RECENT_KEY);
  } catch {
    // blocked storage: nothing was kept
  }
}
