/**
 * The self-hosted player's controls talk to this interface, never to hls.js directly (ADR-0009).
 * YouTube videos use YouTube's own player instead (ADR-0012).
 */
import type { components } from "@moc/api-client";

export type Playable = components["schemas"]["Playable"];
export type PlaybackState = "loading" | "playing" | "paused" | "buffering" | "ended";
export type ProviderError = "unavailable" | "network" | "media";
/** One selectable quality; `id` -1 is "Auto". `height` is the shorter side ("720p"). */
export type Quality = { id: number; height: number };

export interface ProviderCallbacks {
  time(seconds: number): void;
  duration(seconds: number): void;
  state(state: PlaybackState): void;
  qualities(list: Quality[], current: number): void;
  error(kind: ProviderError): void;
}

export interface Supports {
  /** a quality menu (Auto only when the browser picks the quality itself) */
  quality: boolean;
  pip: boolean;
  thumbnails: boolean;
  volume: boolean;
}

export interface Provider {
  readonly supports: Supports;
  play(): Promise<void>;
  pause(): void;
  seek(seconds: number): void;
  setRate(rate: number): void;
  setVolume(volume: number): void;
  setMuted(muted: boolean): void;
  setQuality(id: number): void;
  setCaptions(language: string | null): void;
  togglePip(): Promise<void>;
  /** iPhone Safari: the only fullscreen a <video> can enter */
  nativeFullscreen?(): void;
  destroy(): void;
}

export type ProviderOptions = { start: number; autoplay: boolean };

export type CreateProvider = (
  host: HTMLElement,
  playable: Playable,
  callbacks: ProviderCallbacks,
  options: ProviderOptions,
) => Promise<Provider>;
