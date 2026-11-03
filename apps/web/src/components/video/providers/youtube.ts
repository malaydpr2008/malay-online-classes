/**
 * YouTube provider (ADR-0002, 004 research R6, FR-021): the IFrame Player API on the privacy-enhanced
 * host, loaded only after the Visitor presses play. Our controls drive it (`controls=0`); captions
 * are drawn by our overlay from the lesson's VTT. YouTube does not allow choosing the quality,
 * scrub thumbnails or picture-in-picture, so those controls are hidden (US3-3).
 */
import type { CreateProvider, Provider } from "../provider";

type YTPlayer = {
  playVideo(): void;
  pauseVideo(): void;
  seekTo(seconds: number, allowSeekAhead: boolean): void;
  setPlaybackRate(rate: number): void;
  setVolume(volume: number): void;
  mute(): void;
  unMute(): void;
  getCurrentTime(): number;
  getDuration(): number;
  destroy(): void;
};
type YTNamespace = {
  Player: new (element: HTMLElement, options: Record<string, unknown>) => YTPlayer;
  PlayerState: { ENDED: 0; PLAYING: 1; PAUSED: 2; BUFFERING: 3; CUED: 5 };
};

declare global {
  interface Window {
    YT?: YTNamespace;
    onYouTubeIframeAPIReady?: () => void;
  }
}

export const IFRAME_API = "https://www.youtube.com/iframe_api";
export const PLAYER_HOST = "https://www.youtube-nocookie.com";
const UNAVAILABLE = new Set([2, 100, 101, 150]);

let api: Promise<YTNamespace> | null = null;

function loadApi(): Promise<YTNamespace> {
  if (window.YT?.Player) return Promise.resolve(window.YT);
  api ??= new Promise<YTNamespace>((resolve, reject) => {
    const previous = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = () => {
      previous?.();
      if (window.YT) resolve(window.YT);
    };
    const script = document.createElement("script");
    script.src = IFRAME_API;
    script.async = true;
    script.onerror = () => {
      api = null;
      reject(new Error("YouTube IFrame API could not load"));
    };
    document.head.appendChild(script);
  });
  return api;
}

export const createYouTubeProvider: CreateProvider = async (host, playable, callbacks, options) => {
  const YT = await loadApi();
  const mount = document.createElement("div");
  host.appendChild(mount);
  let poll = 0;

  function startPolling(player: YTPlayer) {
    window.clearInterval(poll);
    poll = window.setInterval(() => callbacks.time(player.getCurrentTime()), 250);
  }

  const player = await new Promise<YTPlayer>((resolve) => {
    const instance: YTPlayer = new YT.Player(mount, {
      host: PLAYER_HOST,
      videoId: playable.youtube_id ?? "",
      playerVars: {
        controls: 0,
        disablekb: 1,
        rel: 0,
        playsinline: 1,
        iv_load_policy: 3,
        cc_load_policy: 0,
        fs: 0,
        start: Math.floor(options.start),
        autoplay: options.autoplay ? 1 : 0,
        origin: window.location.origin,
      },
      events: {
        onReady: () => {
          callbacks.duration(instance.getDuration());
          callbacks.qualities([], -1);
          callbacks.state(options.autoplay ? "buffering" : "paused");
          resolve(instance);
        },
        onStateChange: (event: { data: number }) => {
          const states = YT.PlayerState;
          if (event.data === states.PLAYING) {
            callbacks.state("playing");
            callbacks.duration(instance.getDuration());
            startPolling(instance);
            return;
          }
          window.clearInterval(poll);
          callbacks.time(instance.getCurrentTime());
          if (event.data === states.PAUSED || event.data === states.CUED) callbacks.state("paused");
          else if (event.data === states.BUFFERING) callbacks.state("buffering");
          else if (event.data === states.ENDED) callbacks.state("ended");
        },
        onError: (event: { data: number }) => {
          callbacks.error(UNAVAILABLE.has(event.data) ? "unavailable" : "media");
          resolve(instance);
        },
      },
    });
  });

  const provider: Provider = {
    supports: { quality: false, pip: false, thumbnails: false, nativeCaptions: false, volume: true },
    async play() {
      player.playVideo();
    },
    pause: () => player.pauseVideo(),
    seek: (seconds) => {
      player.seekTo(Math.max(0, seconds), true);
      callbacks.time(seconds);
    },
    setRate: (rate) => player.setPlaybackRate(rate),
    setVolume: (volume) => player.setVolume(Math.round(volume * 100)),
    setMuted: (muted) => (muted ? player.mute() : player.unMute()),
    setQuality: () => undefined,
    setCaptions: () => undefined, // drawn by the player's overlay
    togglePip: () => Promise.reject(new Error("not supported")),
    destroy() {
      window.clearInterval(poll);
      player.destroy();
      mount.remove();
    },
  };
  return provider;
};
