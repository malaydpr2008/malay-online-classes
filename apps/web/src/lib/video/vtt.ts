/**
 * Tiny WebVTT reader (slice 004): scrub thumbnails (`thumbs_001.jpg#xywh=x,y,w,h`) and caption cues
 * drawn by our overlay for YouTube videos. Not a full parser: no regions, styles or positioning.
 */

export type Cue = { start: number; end: number; text: string };
export type Thumbnail = { start: number; end: number; url: string; x: number; y: number; w: number; h: number };

const TIMING = /^((?:\d+:)?\d{2}:\d{2}\.\d{3})\s+-->\s+((?:\d+:)?\d{2}:\d{2}\.\d{3})/;
const XYWH = /^(.+)#xywh=(\d+),(\d+),(\d+),(\d+)$/;

function seconds(stamp: string): number {
  return stamp.split(":").reduce((total, part) => total * 60 + Number(part), 0);
}

export function parseCues(text: string): Cue[] {
  const cues: Cue[] = [];
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  let i = 0;
  while (i < lines.length) {
    const match = TIMING.exec((lines[i] ?? "").trim());
    i += 1;
    if (!match?.[1] || !match[2]) continue;
    const body: string[] = [];
    while (i < lines.length && (lines[i] ?? "").trim() !== "") {
      body.push(lines[i] ?? "");
      i += 1;
    }
    cues.push({
      start: seconds(match[1]),
      end: seconds(match[2]),
      text: body
        .join("\n")
        .replace(/<[^>]+>/g, "")
        .trim(),
    });
  }
  return cues;
}

/** Thumbnail cues with sprite URLs resolved against the VTT file's URL. */
export function parseThumbnails(text: string, vttUrl: string): Thumbnail[] {
  const base = vttUrl.slice(0, vttUrl.lastIndexOf("/") + 1);
  return parseCues(text).flatMap((cue) => {
    const [, file, x, y, w, h] = XYWH.exec(cue.text) ?? [];
    if (!file) return [];
    const url = /^(https?:)?\//.test(file) ? file : base + file;
    return [{ start: cue.start, end: cue.end, url, x: Number(x), y: Number(y), w: Number(w), h: Number(h) }];
  });
}

/** The cue active at `time` (binary search; cues are sorted by start). */
export function cueAt<T extends { start: number; end: number }>(cues: T[], time: number): T | null {
  let low = 0;
  let high = cues.length - 1;
  while (low <= high) {
    const mid = (low + high) >> 1;
    const cue = cues[mid];
    if (!cue) return null;
    if (cue.end <= time) low = mid + 1;
    else if (cue.start > time) high = mid - 1;
    else return cue;
  }
  return null;
}
