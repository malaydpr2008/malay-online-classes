/** Video times (slice 004): `?t=` start links and clock labels. Latin digits in both locales. */

/** Seconds from `?t=95`, `?t=1m35s`, `?t=1h2m3s` or `?t=1:35`; null when not a valid time. */
export function parseStartTime(value: string | null | undefined): number | null {
  if (!value) return null;
  const text = value.trim().toLowerCase();
  if (/^\d+(\.\d+)?$/.test(text)) return Math.floor(Number(text));
  const units = /^(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?$/.exec(text);
  if (units && text !== "") {
    const [, h = "0", m = "0", s = "0"] = units;
    return Number(h) * 3600 + Number(m) * 60 + Number(s);
  }
  const clock = /^(?:(\d+):)?(\d{1,2}):(\d{2})$/.exec(text);
  if (clock) {
    const [, h = "0", m, s] = clock;
    if (Number(s) >= 60) return null;
    return Number(h) * 3600 + Number(m) * 60 + Number(s);
  }
  return null;
}

/** `4:05` or `1:02:03` (hours only when the video is that long). */
export function formatClock(seconds: number, withHours = false): string {
  const total = Math.max(0, Math.floor(Number.isFinite(seconds) ? seconds : 0));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = String(total % 60).padStart(2, "0");
  return h > 0 || withHours ? `${h}:${String(m).padStart(2, "0")}:${s}` : `${m}:${s}`;
}
