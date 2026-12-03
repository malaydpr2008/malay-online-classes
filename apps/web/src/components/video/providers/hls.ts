/**
 * Self-hosted HLS (004 research R6): hls.js (light build) where Media Source / Managed Media Source
 * exists (Android, desktop, iPadOS, iOS 17.1+); native HLS otherwise (older iPhones), where Safari
 * picks the quality itself. Captions are the <track> elements the player renders in the <video>.
 */
import type { CreateProvider, Provider, ProviderCallbacks, Quality } from "../provider";

type HlsModule = typeof import("hls.js/light");

function hasMediaSource(): boolean {
  return typeof window !== "undefined" && ("MediaSource" in window || "ManagedMediaSource" in window);
}

export function wireMediaEvents(video: HTMLVideoElement, callbacks: ProviderCallbacks): () => void {
  // WebKit can resume after `waiting` without firing `playing` (seen in CI, home-cloud R22): the time moves on while
  // the spinner stays. So while buffering, time moving forward in an unpaused video means it is playing again.
  let buffering = false;
  let bufferedAt = 0;
  const setState = (state: "playing" | "paused" | "buffering" | "ended") => {
    buffering = state === "buffering";
    if (buffering) bufferedAt = video.currentTime;
    callbacks.state(state);
  };
  const handlers: [string, () => void][] = [
    [
      "timeupdate",
      () => {
        callbacks.time(video.currentTime);
        if (buffering && !video.paused && !video.seeking && video.currentTime > bufferedAt) setState("playing");
      },
    ],
    ["durationchange", () => Number.isFinite(video.duration) && callbacks.duration(video.duration)],
    ["playing", () => setState("playing")],
    ["pause", () => setState(video.ended ? "ended" : "paused")],
    ["waiting", () => setState("buffering")],
    ["ended", () => setState("ended")],
    ["error", () => callbacks.error(video.error?.code === 2 ? "network" : "media")],
  ];
  handlers.forEach(([name, handler]) => video.addEventListener(name, handler));
  return () => handlers.forEach(([name, handler]) => video.removeEventListener(name, handler));
}

export const createHlsProvider: CreateProvider = async (host, playable, callbacks, options) => {
  const video = host as HTMLVideoElement;
  const source = playable.hls_url ?? "";
  const unwire = wireMediaEvents(video, callbacks);
  let hls: InstanceType<HlsModule["default"]> | null = null;

  if (hasMediaSource()) {
    const { default: Hls } = await import("hls.js/light");
    if (Hls.isSupported()) {
      // Managed Media Source (iOS) needs AirPlay disabled or an alternate source
      video.disableRemotePlayback = true;
      hls = new Hls({ capLevelToPlayerSize: true, startPosition: options.start, maxBufferLength: 30 });
      hls.on(Hls.Events.MANIFEST_PARSED, () => {
        const list: Quality[] = (hls?.levels ?? []).map((level, id) => ({
          id,
          height: Math.min(level.width || level.height, level.height || level.width),
        }));
        callbacks.qualities(list, -1);
      });
      hls.on(Hls.Events.ERROR, (_event, data) => {
        if (!data.fatal) return;
        if (data.type === Hls.ErrorTypes.NETWORK_ERROR) {
          callbacks.error("network");
          hls?.startLoad();
        } else if (data.type === Hls.ErrorTypes.MEDIA_ERROR) {
          hls?.recoverMediaError();
        } else {
          callbacks.error("media");
        }
      });
      hls.loadSource(source);
      hls.attachMedia(video);
    }
  }
  if (!hls) {
    video.src = source; // native HLS (Safari)
    if (options.start > 0) {
      video.addEventListener("loadedmetadata", () => (video.currentTime = options.start), { once: true });
    }
    callbacks.qualities([], -1);
  }

  const pipSupported =
    (typeof document !== "undefined" && document.pictureInPictureEnabled && !video.disablePictureInPicture) ||
    "webkitSetPresentationMode" in video;

  const provider: Provider = {
    supports: { quality: true, pip: Boolean(pipSupported), thumbnails: true, volume: true },
    async play() {
      await video.play();
    },
    pause: () => video.pause(),
    seek: (seconds) => {
      video.currentTime = Math.max(0, seconds);
    },
    setRate: (rate) => {
      video.playbackRate = rate;
    },
    setVolume: (volume) => {
      video.volume = volume;
    },
    setMuted: (muted) => {
      video.muted = muted;
    },
    setQuality: (id) => {
      if (hls) hls.currentLevel = id; // -1 = automatic
    },
    setCaptions: (language) => {
      Array.from(video.textTracks).forEach((track) => {
        track.mode = language && track.language === language ? "showing" : "disabled";
      });
    },
    async togglePip() {
      const webkit = video as HTMLVideoElement & { webkitSetPresentationMode?: (mode: string) => void };
      if (document.pictureInPictureElement) await document.exitPictureInPicture();
      else if (document.pictureInPictureEnabled) await video.requestPictureInPicture();
      else webkit.webkitSetPresentationMode?.("picture-in-picture");
    },
    nativeFullscreen() {
      (video as HTMLVideoElement & { webkitEnterFullscreen?: () => void }).webkitEnterFullscreen?.();
    },
    destroy() {
      unwire();
      hls?.destroy();
      video.removeAttribute("src");
      video.load();
    },
  };
  if (options.autoplay) provider.play().catch(() => callbacks.state("paused"));
  return provider;
};
