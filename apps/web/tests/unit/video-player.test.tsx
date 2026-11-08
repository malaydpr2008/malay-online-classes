import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { currentIndex, SEEK_EVENT, TIME_EVENT } from "@/components/video/events";
import { keyAction, nextSpeed, ownsKeys } from "@/components/video/keyboard";
import type { VideoLabels } from "@/components/video/labels";
import { MarkerList } from "@/components/video/MarkerList";
import type { Playable, Provider, ProviderCallbacks, Supports } from "@/components/video/provider";
import en from "../../messages/en.json";

const labels = en.video as VideoLabels;

describe("keyboard map (US2-7)", () => {
  it.each([
    [" ", { type: "toggle" }],
    ["k", { type: "toggle" }],
    ["j", { type: "skip", seconds: -10 }],
    ["L", { type: "skip", seconds: 10 }],
    ["ArrowLeft", { type: "skip", seconds: -5 }],
    ["ArrowUp", { type: "volume", delta: 0.1 }],
    ["m", { type: "mute" }],
    ["c", { type: "captions" }],
    ["f", { type: "fullscreen" }],
    [">", { type: "speed", step: 1 }],
    ["<", { type: "speed", step: -1 }],
    ["7", { type: "jump", fraction: 0.7 }],
    ["?", { type: "shortcuts" }],
  ])("%s", (key, action) => {
    expect(keyAction(key)).toEqual(action);
  });

  it("ignores other keys and keys owned by inputs", () => {
    expect(keyAction("x")).toBeNull();
    const range = Object.assign(document.createElement("input"), { type: "range" });
    expect(ownsKeys(range, "ArrowLeft")).toBe(true);
    expect(ownsKeys(range, "k")).toBe(false);
    expect(ownsKeys(document.createElement("textarea"), "k")).toBe(true);
    expect(ownsKeys(document.createElement("button"), " ")).toBe(true);
  });

  it("steps speeds within 0.5–2×", () => {
    expect(nextSpeed(1, 1)).toBe(1.25);
    expect(nextSpeed(2, 1)).toBe(2);
    expect(nextSpeed(0.5, -1)).toBe(0.5);
  });
});

describe("current marker / transcript line", () => {
  it("is the last one started", () => {
    expect(currentIndex([0, 5, 12], 0)).toBe(0);
    expect(currentIndex([0, 5, 12], 11.5)).toBe(1);
    expect(currentIndex([0, 5, 12], 11.9)).toBe(2); // 0.25 s look-ahead after a seek
    expect(currentIndex([5, 12], 1)).toBe(-1);
  });
});

const PLAYABLE: Playable = {
  provider: "self",
  title: "Shapes",
  duration_seconds: 120,
  aspect_ratio: 16 / 9,
  has_audio: true,
  poster: null,
  hls_url: "/media/videos/tok/master.m3u8",
  thumbnails_url: null,
  youtube_id: null,
  embed_url: "/embed/video/tok",
  captions: [
    { language: "en", label: "English", src: "/media/captions/en.vtt" },
    { language: "hi", label: "Hindi", src: "/media/captions/hi.vtt" },
  ],
  markers: [
    { time: 0, label: "Intro" },
    { time: 60, label: "Middle" },
  ],
  transcript: null,
};

// a fake provider stands in for hls.js: the contract the controls rely on
const fake = vi.hoisted(() => ({
  provider: null as unknown as Provider,
  callbacks: null as unknown as ProviderCallbacks,
  supports: {} as Partial<Supports>,
}));

function makeProvider(supports: Partial<Supports> = {}): Provider {
  return {
    supports: { quality: true, pip: false, thumbnails: false, volume: true, ...supports },
    play: vi.fn(async () => fake.callbacks.state("playing")),
    pause: vi.fn(() => fake.callbacks.state("paused")),
    seek: vi.fn(),
    setRate: vi.fn(),
    setVolume: vi.fn(),
    setMuted: vi.fn(),
    setQuality: vi.fn(),
    setCaptions: vi.fn(),
    togglePip: vi.fn(async () => undefined),
    destroy: vi.fn(),
  };
}

vi.mock("@/components/video/providers/hls", () => ({
  createHlsProvider: async (_host: HTMLElement, _p: Playable, callbacks: ProviderCallbacks) => {
    fake.callbacks = callbacks;
    fake.provider = makeProvider(fake.supports);
    callbacks.qualities(
      [
        { id: 0, height: 360 },
        { id: 1, height: 720 },
      ],
      -1,
    );
    callbacks.state("playing");
    return fake.provider;
  },
}));

async function renderPlayer() {
  const { Player } = await import("@/components/video/Player");
  render(<Player playable={PLAYABLE} labels={labels} />);
  const region = await screen.findByRole("region", { name: "Video player: Shapes" });
  await waitFor(() => expect(fake.provider).toBeTruthy());
  await waitFor(() => expect(region).toHaveAttribute("data-state", "playing"));
  return region;
}

describe("Player controls", () => {
  beforeEach(() => {
    fake.supports = {};
    fake.provider = null as unknown as Provider;
    localStorage.clear();
  });
  afterEach(() => vi.clearAllMocks());

  it("names every control and hides unsupported ones", async () => {
    const region = await renderPlayer();
    for (const name of [
      "Pause",
      "Back 10 seconds",
      "Forward 10 seconds",
      "Mute",
      "Full screen",
      "Keyboard shortcuts",
    ]) {
      expect(within(region).getByRole("button", { name })).toBeInTheDocument();
    }
    expect(within(region).getByRole("slider", { name: "Seek" })).toHaveAttribute("aria-valuetext", "0:00 of 2:00");
    expect(within(region).getByRole("button", { name: "Quality: Auto" })).toBeInTheDocument();
    expect(within(region).queryByRole("button", { name: "Picture in picture" })).toBeNull(); // pip unsupported
  });

  it("keyboard drives the provider and announces changes", async () => {
    const region = await renderPlayer();
    fireEvent.keyDown(region, { key: "k" });
    expect(fake.provider.pause).toHaveBeenCalled();
    fireEvent.keyDown(region, { key: "l" });
    expect(fake.provider.seek).toHaveBeenLastCalledWith(10);
    fireEvent.keyDown(region, { key: ">" });
    expect(fake.provider.setRate).toHaveBeenLastCalledWith(1.25);
    fireEvent.keyDown(region, { key: "c" });
    expect(fake.provider.setCaptions).toHaveBeenLastCalledWith("en");
    fireEvent.keyDown(region, { key: "5" });
    expect(fake.provider.seek).toHaveBeenLastCalledWith(60);
    await waitFor(() => expect(region.querySelector("[aria-live]")).toHaveTextContent("At 1:00"));
    expect(localStorage.getItem("moc.video.rate")).toBe("1.25");
    expect(localStorage.getItem("moc.video.captions")).toBe("en");
  });

  it("menus are menu buttons with radio items", async () => {
    const region = await renderPlayer();
    fireEvent.click(within(region).getByRole("button", { name: "Speed: Normal" }));
    const menu = screen.getByRole("menu", { name: "Speed" });
    expect(within(menu).getByRole("menuitemradio", { name: /Normal/ })).toHaveAttribute("aria-checked", "true");
    fireEvent.click(within(menu).getByRole("menuitemradio", { name: /1.5×/ }));
    expect(fake.provider.setRate).toHaveBeenLastCalledWith(1.5);
    expect(screen.queryByRole("menu")).toBeNull();
  });

  it("follows seek requests from the page and reports its time", async () => {
    await renderPlayer();
    const times: number[] = [];
    window.addEventListener(TIME_EVENT, (event) => times.push((event as CustomEvent).detail.time));
    act(() => {
      window.dispatchEvent(new CustomEvent(SEEK_EVENT, { detail: { time: 42, play: true } }));
    });
    expect(fake.provider.seek).toHaveBeenLastCalledWith(42);
    act(() => fake.callbacks.time(43.2));
    expect(times).toContain(43.2);
  });

  it("hides the quality menu and volume when the provider cannot do them", async () => {
    fake.supports = { quality: false, volume: false };
    const region = await renderPlayer();
    expect(within(region).queryByRole("button", { name: /^Quality/ })).toBeNull();
    expect(within(region).queryByRole("button", { name: "Mute" })).toBeNull();
  });
});

describe("MarkerList", () => {
  it("seeks on press and marks the current chapter", () => {
    const seeks: number[] = [];
    window.addEventListener(SEEK_EVENT, (event) => seeks.push((event as CustomEvent).detail.time));
    render(<MarkerList markers={PLAYABLE.markers} heading="Chapters" />);
    fireEvent.click(screen.getByRole("button", { name: "1:00 Middle" }));
    expect(seeks).toEqual([60]);
    act(() => {
      window.dispatchEvent(new CustomEvent(TIME_EVENT, { detail: { time: 61 } }));
    });
    expect(screen.getByRole("button", { name: "1:00 Middle" })).toHaveAttribute("aria-current", "true");
  });
});
