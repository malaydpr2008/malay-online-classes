/**
 * YouTube's player (ADR-0012, FR-021): the IFrame Player API on the privacy-enhanced host, loaded only
 * after the Visitor presses play. YouTube's own controls, captions, keyboard keys and fullscreen stay on.
 * We only read its time and state, and seek when a marker or transcript line asks.
 */
import type { Playable, Provider, ProviderCallbacks, ProviderOptions } from "../provider";

export type YouTubeControls = Pick<Provider, "play" | "seek" | "destroy">;

type YTPlayer = {
  playVideo(): void;
  seekTo(seconds: number, allowSeekAhead: boolean): void;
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

export async function createYouTubeProvider(
  host: HTMLElement,
  playable: Playable,
  callbacks: Omit<ProviderCallbacks, "qualities">,
  options: ProviderOptions,
): Promise<YouTubeControls> {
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
        controls: 1,
        rel: 0,
        playsinline: 1,
        start: Math.floor(options.start),
        autoplay: options.autoplay ? 1 : 0,
        origin: window.location.origin,
      },
      events: {
        onReady: () => {
          callbacks.duration(instance.getDuration());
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

  return {
    async play() {
      player.playVideo();
    },
    seek: (seconds) => {
      player.seekTo(Math.max(0, seconds), true);
      callbacks.time(seconds);
    },
    destroy() {
      window.clearInterval(poll);
      player.destroy();
      mount.remove();
    },
  };
}
