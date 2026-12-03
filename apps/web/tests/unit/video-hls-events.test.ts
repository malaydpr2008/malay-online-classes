import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ProviderCallbacks } from "@/components/video/provider";
import { STUCK_SEEK_MS, wireMediaEvents } from "@/components/video/providers/hls";

// A <video> stand-in: `play(t)` moves the playhead as playback does; assigning `currentTime` starts a seek, as on a
// real element (fires `seeking`, sets `seeking`). Events come from EventTarget.
function fakeVideo() {
  const video = Object.assign(new EventTarget(), { paused: false, seeking: false, ended: false, seeks: 0 });
  let time = 0;
  Object.defineProperty(video, "currentTime", {
    get: () => time,
    set: (value: number) => {
      time = value;
      video.seeks += 1;
      video.seeking = true;
      video.dispatchEvent(new Event("seeking"));
    },
  });
  const play = (to: number) => {
    time = to;
    video.dispatchEvent(new Event("timeupdate"));
  };
  return Object.assign(video as typeof video & HTMLVideoElement, { play });
}

function wire() {
  const video = fakeVideo();
  const state = vi.fn();
  const callbacks = { state, time: vi.fn(), duration: vi.fn(), error: vi.fn() } as unknown as ProviderCallbacks;
  const unwire = wireMediaEvents(video, callbacks);
  const fire = (name: string) => video.dispatchEvent(new Event(name));
  return { video, state, fire, unwire };
}

describe("HLS media events (home-cloud R22)", () => {
  it("leaves buffering when time moves on even if `playing` never comes (WebKit)", () => {
    const { video, state, fire } = wire();
    video.play(1);
    fire("waiting");
    expect(state).toHaveBeenLastCalledWith("buffering");
    video.play(1); // a timeupdate without progress keeps the spinner
    expect(state).toHaveBeenLastCalledWith("buffering");
    video.play(1.25);
    expect(state).toHaveBeenLastCalledWith("playing");
  });

  it("stays buffering while paused or seeking", () => {
    const { video, state, fire } = wire();
    fire("waiting");
    video.currentTime = 5; // a seek in progress
    video.play(5.5);
    video.seeking = false;
    video.paused = true;
    video.play(6);
    expect(state).toHaveBeenLastCalledWith("buffering");
  });

  it("reports `playing` once, not on every timeupdate", () => {
    const { video, state, fire } = wire();
    fire("playing");
    video.play(2);
    video.play(3);
    expect(state.mock.calls).toEqual([["playing"]]);
  });
});

describe("stuck seeks (WebKit, home-cloud G5)", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("re-issues a seek that never finishes, at most three times", () => {
    const { video } = wire();
    video.currentTime = 0.18; // hls.js skipping the 0.08 s start gap; WebKit never fires `seeked`
    expect(video.seeks).toBe(1);
    vi.advanceTimersByTime(STUCK_SEEK_MS);
    expect(video.seeks).toBe(2);
    expect(video.currentTime).toBe(0.18); // the same place, not a jump
    vi.advanceTimersByTime(STUCK_SEEK_MS * 5);
    expect(video.seeks).toBe(4); // 1 + 3 tries, then it gives up
  });

  it("leaves a seek alone once it has finished, and starts counting again for the next one", () => {
    const { video, fire } = wire();
    video.currentTime = 4;
    video.seeking = false;
    fire("seeked");
    vi.advanceTimersByTime(STUCK_SEEK_MS * 3);
    expect(video.seeks).toBe(1);
    video.currentTime = 9;
    vi.advanceTimersByTime(STUCK_SEEK_MS);
    expect(video.seeks).toBe(3);
  });

  it("stops watching when the player is destroyed", () => {
    const { video, unwire } = wire();
    video.currentTime = 2;
    unwire();
    vi.advanceTimersByTime(STUCK_SEEK_MS * 3);
    expect(video.seeks).toBe(1);
  });
});
