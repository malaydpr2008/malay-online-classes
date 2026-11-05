/**
 * Page-level video events (004 research R8): marker lists and transcripts ask the player to seek
 * (loading it first when needed); the player tells them the current time so they can highlight.
 */

export const SEEK_EVENT = "moc:video-seek";
export const TIME_EVENT = "moc:video-time";
export const STATE_EVENT = "moc:video-state";
export const RESUME_EVENT = "moc:video-resume";

export type SeekDetail = { time: number; play: boolean };
export type TimeDetail = { time: number };
export type StateDetail = { state: string; time: number; duration: number };
export type ResumeDetail = { time: number };

let pendingResume: number | null = null;

/** Where the poster should start (005 research R8). Kept for a stage that hydrates later. */
export function requestResume(time: number): void {
  pendingResume = time;
  window.dispatchEvent(new CustomEvent<ResumeDetail>(RESUME_EVENT, { detail: { time } }));
}

export function takePendingResume(): number | null {
  const time = pendingResume;
  pendingResume = null;
  return time;
}

export function announceState(state: string, time: number, duration: number): void {
  window.dispatchEvent(new CustomEvent<StateDetail>(STATE_EVENT, { detail: { state, time, duration } }));
}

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
