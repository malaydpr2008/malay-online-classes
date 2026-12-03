import { describe, expect, it, vi } from "vitest";
import type { ProviderCallbacks } from "@/components/video/provider";
import { wireMediaEvents } from "@/components/video/providers/hls";

// A <video> stand-in whose playback fields the test sets; events come from EventTarget.
function fakeVideo() {
  const video = Object.assign(new EventTarget(), { currentTime: 0, paused: false, seeking: false, ended: false });
  return video as typeof video & HTMLVideoElement;
}

function wire() {
  const video = fakeVideo();
  const state = vi.fn();
  const callbacks = { state, time: vi.fn(), duration: vi.fn(), error: vi.fn() } as unknown as ProviderCallbacks;
  wireMediaEvents(video, callbacks);
  const fire = (name: string) => video.dispatchEvent(new Event(name));
  return { video, state, fire };
}

describe("HLS media events (home-cloud R22)", () => {
  it("leaves buffering when time moves on even if `playing` never comes (WebKit)", () => {
    const { video, state, fire } = wire();
    video.currentTime = 1;
    fire("waiting");
    expect(state).toHaveBeenLastCalledWith("buffering");
    video.currentTime = 1; // a timeupdate without progress keeps the spinner
    fire("timeupdate");
    expect(state).toHaveBeenLastCalledWith("buffering");
    video.currentTime = 1.25;
    fire("timeupdate");
    expect(state).toHaveBeenLastCalledWith("playing");
  });

  it("stays buffering while paused or seeking", () => {
    const { video, state, fire } = wire();
    fire("waiting");
    video.seeking = true;
    video.currentTime = 5;
    fire("timeupdate");
    video.seeking = false;
    video.paused = true;
    video.currentTime = 6;
    fire("timeupdate");
    expect(state).toHaveBeenLastCalledWith("buffering");
  });

  it("reports `playing` once, not on every timeupdate", () => {
    const { video, state, fire } = wire();
    fire("playing");
    video.currentTime = 2;
    fire("timeupdate");
    video.currentTime = 3;
    fire("timeupdate");
    expect(state.mock.calls).toEqual([["playing"]]);
  });
});
