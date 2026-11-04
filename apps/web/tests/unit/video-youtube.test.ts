// YouTube provider contract (004 research R6, US3): driven through a stub of the IFrame Player API.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Playable, ProviderCallbacks } from "@/components/video/provider";
import { createYouTubeProvider, IFRAME_API, PLAYER_HOST } from "@/components/video/providers/youtube";

type Handlers = {
  onReady: () => void;
  onStateChange: (event: { data: number }) => void;
  onError: (event: { data: number }) => void;
};

const PLAYABLE = {
  provider: "youtube",
  title: "Talk",
  duration_seconds: 212,
  aspect_ratio: 16 / 9,
  has_audio: true,
  poster: null,
  hls_url: null,
  thumbnails_url: null,
  youtube_id: "dQw4w9WgXcQ",
  captions: [],
  markers: [],
  transcript: null,
} satisfies Playable;

let options: Record<string, unknown> = {};
let handlers: Handlers;
const player = {
  playVideo: vi.fn(),
  pauseVideo: vi.fn(),
  seekTo: vi.fn(),
  setPlaybackRate: vi.fn(),
  setVolume: vi.fn(),
  mute: vi.fn(),
  unMute: vi.fn(),
  getCurrentTime: vi.fn(() => 12),
  getDuration: vi.fn(() => 212),
  destroy: vi.fn(),
};

function installStub(error?: number) {
  window.YT = {
    PlayerState: { ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 },
    Player: vi.fn(function (this: unknown, _element: HTMLElement, opts: Record<string, unknown>) {
      options = opts;
      handlers = opts.events as Handlers;
      queueMicrotask(() => (error ? handlers.onError({ data: error }) : handlers.onReady()));
      return player;
    }) as unknown as NonNullable<Window["YT"]>["Player"],
  };
}

function callbacks(): ProviderCallbacks & Record<string, ReturnType<typeof vi.fn>> {
  return { time: vi.fn(), duration: vi.fn(), state: vi.fn(), qualities: vi.fn(), error: vi.fn() };
}

describe("YouTube provider", () => {
  beforeEach(() => vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] }));
  afterEach(() => {
    vi.useRealTimers();
    vi.clearAllMocks();
    delete window.YT;
  });

  it("uses the privacy-enhanced host with our controls only", async () => {
    installStub();
    const cb = callbacks();
    const provider = await createYouTubeProvider(document.createElement("div"), PLAYABLE, cb, {
      start: 30,
      autoplay: true,
    });
    expect(options.host).toBe(PLAYER_HOST);
    expect(options.playerVars).toMatchObject({
      controls: 0,
      disablekb: 1,
      rel: 0,
      playsinline: 1,
      start: 30,
      autoplay: 1,
    });
    expect(cb.duration).toHaveBeenCalledWith(212);
    expect(provider.supports).toEqual({
      quality: false,
      pip: false,
      thumbnails: false,
      nativeCaptions: false,
      volume: true,
    });
  });

  it("drives the YouTube player and reports its state and time", async () => {
    installStub();
    const cb = callbacks();
    const provider = await createYouTubeProvider(document.createElement("div"), PLAYABLE, cb, {
      start: 0,
      autoplay: false,
    });
    await provider.play();
    expect(player.playVideo).toHaveBeenCalled();
    provider.seek(95);
    expect(player.seekTo).toHaveBeenCalledWith(95, true);
    provider.setRate(1.5);
    expect(player.setPlaybackRate).toHaveBeenCalledWith(1.5);
    provider.setVolume(0.4);
    expect(player.setVolume).toHaveBeenCalledWith(40);
    provider.setMuted(true);
    expect(player.mute).toHaveBeenCalled();
    handlers.onStateChange({ data: 1 });
    expect(cb.state).toHaveBeenLastCalledWith("playing");
    vi.advanceTimersByTime(300);
    expect(cb.time).toHaveBeenLastCalledWith(12);
    handlers.onStateChange({ data: 0 });
    expect(cb.state).toHaveBeenLastCalledWith("ended");
    provider.destroy();
    expect(player.destroy).toHaveBeenCalled();
  });

  it.each([100, 101, 150])("error %i means unavailable (US3-5)", async (code) => {
    installStub(code);
    const cb = callbacks();
    await createYouTubeProvider(document.createElement("div"), PLAYABLE, cb, { start: 0, autoplay: true });
    expect(cb.error).toHaveBeenCalledWith("unavailable");
  });

  it("loads the IFrame API only when asked to", async () => {
    expect(document.querySelector(`script[src="${IFRAME_API}"]`)).toBeNull();
    const pending = createYouTubeProvider(document.createElement("div"), PLAYABLE, callbacks(), {
      start: 0,
      autoplay: true,
    });
    expect(document.querySelector(`script[src="${IFRAME_API}"]`)).not.toBeNull();
    installStub();
    window.onYouTubeIframeAPIReady?.();
    await pending;
  });
});
