/**
 * Page-level video events (004 research R8): marker lists and transcripts ask the player to seek
 * (loading it first when needed); the player tells them the current time so they can highlight.
 */

export const SEEK_EVENT = "moc:video-seek";
export const TIME_EVENT = "moc:video-time";

export type SeekDetail = { time: number; play: boolean };
export type TimeDetail = { time: number };

export function requestSeek(time: number, play = true): void {
  window.dispatchEvent(new CustomEvent<SeekDetail>(SEEK_EVENT, { detail: { time, play } }));
}

export function announceTime(time: number): void {
  window.dispatchEvent(new CustomEvent<TimeDetail>(TIME_EVENT, { detail: { time } }));
}

/** The index of the last item starting at or before `time` (markers and timed transcript lines). */
export function currentIndex(starts: number[], time: number): number {
  let index = -1;
  starts.forEach((start, i) => {
    if (start <= time + 0.25) index = i;
  });
  return index;
}
