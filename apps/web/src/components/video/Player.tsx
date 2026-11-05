"use client";

import {
  Captions,
  Gauge,
  Keyboard,
  Maximize,
  Minimize,
  Pause,
  PictureInPicture2,
  Play,
  RotateCcw,
  RotateCw,
  Settings2,
  Volume2,
  VolumeX,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { formatClock } from "@/lib/video/time";
import { type Cue, cueAt, parseCues, parseThumbnails, type Thumbnail } from "@/lib/video/vtt";
import { announceState, announceTime, SEEK_EVENT, type SeekDetail } from "./events";
import { keyAction, nextSpeed, ownsKeys, SPEEDS } from "./keyboard";
import { fmt, type VideoLabels } from "./labels";
import { Menu } from "./Menu";
import type { Playable, PlaybackState, Provider, ProviderError, Quality } from "./provider";

const PREFS = { rate: "moc.video.rate", captions: "moc.video.captions", volume: "moc.video.volume" };

function readPref(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writePref(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // private mode: preferences just aren't remembered
  }
}

type Props = {
  playable: Playable;
  labels: VideoLabels;
  /** seconds to start at (`?t=`) */
  start?: number;
  autoplay?: boolean;
  className?: string;
};

/**
 * The video player (004 FR-017–FR-020, contracts/web-routes.md): one UI for every provider, keyboard
 * map, menus, marker ticks, scrub thumbnails, captions, preferences. Loaded only after a press.
 */
export function Player({ playable, labels, start = 0, autoplay = true, className = "" }: Props) {
  const root = useRef<HTMLDivElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const hostRef = useRef<HTMLDivElement>(null);
  const provider = useRef<Provider | null>(null);
  const hideTimer = useRef<number>(0);
  const lastSecond = useRef(-1);
  const lastTime = useRef(start);
  const closeHelp = useRef<HTMLButtonElement>(null);

  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<PlaybackState>("loading");
  const [current, setCurrent] = useState(start);
  const [duration, setDuration] = useState(playable.duration_seconds ?? 0);
  const [scrub, setScrub] = useState<number | null>(null);
  const [hover, setHover] = useState<{ time: number; x: number } | null>(null);
  const [volume, setVolume] = useState(1);
  const [muted, setMuted] = useState(false);
  const [rate, setRate] = useState(1);
  const [qualities, setQualities] = useState<Quality[]>([]);
  const [quality, setQuality] = useState(-1);
  const [captions, setCaptions] = useState<string | null>(null);
  const [cueCache, setCueCache] = useState<Record<string, Cue[]>>({});
  const [thumbnails, setThumbnails] = useState<Thumbnail[]>([]);
  const [error, setError] = useState<ProviderError | null>(null);
  const [fullscreen, setFullscreen] = useState(false);
  const [active, setActive] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);
  const [help, setHelp] = useState(false);
  const [announcement, setAnnouncement] = useState("");
  const [supports, setSupports] = useState<Provider["supports"] | null>(null);

  const isYouTube = playable.provider === "youtube";
  const withHours = duration >= 3600;
  const shown = scrub ?? current;
  const playing = state === "playing" || state === "buffering";
  const markers = playable.markers;

  const say = useCallback((text: string) => {
    // the same text twice in a row must still be announced
    setAnnouncement("");
    window.setTimeout(() => setAnnouncement(text), 30);
  }, []);

  // ---- provider lifecycle -----------------------------------------------------------------
  useEffect(() => {
    let cancelled = false;
    const host = isYouTube ? hostRef.current : videoRef.current;
    if (!host) return;
    const storedRate = Number(readPref(PREFS.rate));
    const storedVolume = Number(readPref(PREFS.volume));
    const storedCaptions = readPref(PREFS.captions);
    (async () => {
      const create = isYouTube
        ? (await import("./providers/youtube")).createYouTubeProvider
        : (await import("./providers/hls")).createHlsProvider;
      const instance = await create(
        host,
        playable,
        {
          time: (seconds) => setCurrent(seconds),
          duration: (seconds) => seconds > 0 && setDuration(seconds),
          state: (next) => setState(next),
          qualities: (list, selected) => {
            setQualities(list);
            setQuality(selected);
          },
          error: (kind) => setError(kind),
        },
        { start, autoplay },
      );
      if (cancelled) {
        instance.destroy();
        return;
      }
      provider.current = instance;
      setSupports(instance.supports);
      if ((SPEEDS as readonly number[]).includes(storedRate)) {
        instance.setRate(storedRate);
        setRate(storedRate);
      }
      if (storedVolume > 0 && storedVolume <= 1) {
        instance.setVolume(storedVolume);
        setVolume(storedVolume);
      }
      if (storedCaptions && playable.captions.some((track) => track.language === storedCaptions)) {
        instance.setCaptions(storedCaptions);
        setCaptions(storedCaptions);
      }
    })().catch(() => !cancelled && setError("media"));
    return () => {
      cancelled = true;
      provider.current?.destroy();
      provider.current = null;
    };
    // a new attempt (Retry) recreates the provider; playable/start are fixed for a mounted player
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attempt]);

  useEffect(() => {
    if (help) closeHelp.current?.focus();
  }, [help]);

  // tell marker lists and transcripts where we are (once per second is enough to highlight)
  useEffect(() => {
    const second = Math.floor(current);
    if (second !== lastSecond.current) {
      lastSecond.current = second;
      announceTime(current);
    }
    lastTime.current = current;
  }, [current]);

  // tell the lesson tracker about playing, pausing and ending (005 research R7)
  useEffect(() => {
    announceState(state, lastTime.current, duration);
    // only a state change is news; the time is reported above
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state]);

  // ---- actions ------------------------------------------------------------------------------
  const seekTo = useCallback(
    (time: number, announce = false) => {
      const target = Math.max(0, Math.min(duration || time, time));
      provider.current?.seek(target);
      setCurrent(target);
      if (announce) say(fmt(labels.announceSeek, { time: formatClock(target, withHours) }));
    },
    [duration, labels.announceSeek, say, withHours],
  );

  const toggle = useCallback(() => {
    const instance = provider.current;
    if (!instance) return;
    if (playing) {
      instance.pause();
      say(labels.announcePaused);
    } else {
      if (state === "ended") instance.seek(0);
      instance.play().catch(() => setState("paused"));
      say(labels.announcePlaying);
    }
  }, [labels.announcePaused, labels.announcePlaying, playing, say, state]);

  const changeRate = useCallback(
    (next: number) => {
      provider.current?.setRate(next);
      setRate(next);
      writePref(PREFS.rate, String(next));
      say(fmt(labels.announceSpeed, { rate: next }));
    },
    [labels.announceSpeed, say],
  );

  const changeVolume = useCallback(
    (next: number) => {
      const value = Math.max(0, Math.min(1, Math.round(next * 100) / 100));
      provider.current?.setVolume(value);
      provider.current?.setMuted(value === 0);
      setVolume(value);
      setMuted(value === 0);
      if (value > 0) writePref(PREFS.volume, String(value));
      say(fmt(labels.announceVolume, { percent: Math.round(value * 100) }));
    },
    [labels.announceVolume, say],
  );

  const toggleMute = useCallback(() => {
    const next = !muted;
    provider.current?.setMuted(next);
    setMuted(next);
    say(next ? labels.announceMuted : fmt(labels.announceVolume, { percent: Math.round(volume * 100) }));
  }, [labels.announceMuted, labels.announceVolume, muted, say, volume]);

  const changeCaptions = useCallback(
    (language: string | null) => {
      provider.current?.setCaptions(language);
      setCaptions(language);
      writePref(PREFS.captions, language);
      const track = playable.captions.find((item) => item.language === language);
      say(track ? fmt(labels.announceCaptions, { language: track.label }) : labels.announceCaptionsOff);
    },
    [labels.announceCaptions, labels.announceCaptionsOff, playable.captions, say],
  );

  const toggleFullscreen = useCallback(() => {
    const element = root.current;
    if (!element) return;
    if (document.fullscreenElement) void document.exitFullscreen();
    else if (element.requestFullscreen) void element.requestFullscreen();
    else provider.current?.nativeFullscreen?.(); // iPhone: only the <video> itself can
  }, []);

  useEffect(() => {
    const sync = () => setFullscreen(document.fullscreenElement === root.current);
    document.addEventListener("fullscreenchange", sync);
    return () => document.removeEventListener("fullscreenchange", sync);
  }, []);

  // page markers / transcript lines ask us to seek
  useEffect(() => {
    function onSeek(event: Event) {
      const { time, play } = (event as CustomEvent<SeekDetail>).detail;
      seekTo(time);
      if (play) provider.current?.play().catch(() => setState("paused"));
    }
    window.addEventListener(SEEK_EVENT, onSeek);
    return () => window.removeEventListener(SEEK_EVENT, onSeek);
  }, [seekTo]);

  // scrub thumbnails (self-hosted) and caption cues for our overlay (YouTube)
  useEffect(() => {
    if (!supports?.thumbnails || !playable.thumbnails_url) return;
    const url = playable.thumbnails_url;
    fetch(url)
      .then((response) => (response.ok ? response.text() : ""))
      .then((text) => setThumbnails(parseThumbnails(text, url)))
      .catch(() => setThumbnails([]));
  }, [supports, playable.thumbnails_url]);

  const overlayNeeded = Boolean(captions && supports && !supports.nativeCaptions);
  useEffect(() => {
    const track = playable.captions.find((item) => item.language === captions);
    if (!overlayNeeded || !track || cueCache[track.language]) return;
    fetch(track.src)
      .then((response) => (response.ok ? response.text() : ""))
      .then((text) => setCueCache((cache) => ({ ...cache, [track.language]: parseCues(text) })))
      .catch(() => undefined);
  }, [captions, overlayNeeded, cueCache, playable.captions]);

  // controls fade while playing without interaction (never while focused or a menu is open)
  const wake = useCallback(() => {
    setActive(true);
    window.clearTimeout(hideTimer.current);
    hideTimer.current = window.setTimeout(() => setActive(false), 2500);
  }, []);
  useEffect(() => () => window.clearTimeout(hideTimer.current), []);

  function onKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
    if (event.ctrlKey || event.metaKey || event.altKey || ownsKeys(event.target, event.key)) return;
    const action = keyAction(event.key);
    if (!action) return;
    event.preventDefault();
    wake();
    switch (action.type) {
      case "toggle":
        return toggle();
      case "skip":
        return seekTo(current + action.seconds, true);
      case "volume":
        return changeVolume((muted ? 0 : volume) + action.delta);
      case "mute":
        return toggleMute();
      case "captions": {
        if (playable.captions.length === 0) return;
        const stored = readPref(PREFS.captions);
        const fallback = playable.captions.find((track) => track.language === stored) ?? playable.captions[0];
        return changeCaptions(captions || !fallback ? null : fallback.language);
      }
      case "fullscreen":
        return toggleFullscreen();
      case "speed":
        return changeRate(nextSpeed(rate, action.step));
      case "jump":
        return seekTo(duration * action.fraction, true);
      case "shortcuts":
        return setHelp(true);
      case "escape":
        setHelp(false);
        root.current?.focus();
        return;
    }
  }

  // ---- seek bar -----------------------------------------------------------------------------
  function hoverAt(event: React.PointerEvent<HTMLDivElement>) {
    const rect = event.currentTarget.getBoundingClientRect();
    const fraction = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
    const ltr = getComputedStyle(event.currentTarget).direction !== "rtl";
    setHover({ time: (ltr ? fraction : 1 - fraction) * duration, x: event.clientX - rect.left });
  }

  function commitScrub() {
    if (scrub !== null) {
      seekTo(scrub);
      setScrub(null);
    }
  }

  const hoverThumb = hover ? cueAt(thumbnails, hover.time) : null;
  const hoverMarker = hover ? [...markers].reverse().find((marker) => marker.time <= hover.time) : undefined;
  const overlay = overlayNeeded && captions ? cueAt(cueCache[captions] ?? [], current) : null;
  const total = formatClock(duration, withHours);
  const qualityOptions = useMemo(
    () => [
      { value: -1, label: labels.qualityAuto },
      ...qualities
        .slice()
        .sort((a, b) => b.height - a.height)
        .map((item) => ({ value: item.id, label: fmt(labels.qualityValue, { height: item.height }) })),
    ],
    [labels.qualityAuto, labels.qualityValue, qualities],
  );
  const showControls = !playing || active || menuOpen;
  const posterSrc = playable.poster?.src;

  return (
    // The player region is focusable and listens for keys on purpose: it is the target of the
    // keyboard shortcuts (US2-7, WCAG 2.1.1); every control inside is also a real button/slider.
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <div
      ref={root}
      role="region"
      aria-label={fmt(labels.player, { title: playable.title })}
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- see above
      tabIndex={0}
      onKeyDown={onKeyDown}
      onPointerMove={wake}
      onFocus={wake}
      data-state={state}
      data-controls={showControls ? "shown" : "hidden"}
      className={`video-player group relative overflow-hidden bg-video text-on-video focus-visible:outline-none ${className}`}
      style={{ aspectRatio: fullscreen ? undefined : String(playable.aspect_ratio) }}
    >
      {isYouTube ? (
        <div ref={hostRef} className="absolute inset-0 [&_iframe]:size-full" />
      ) : (
        // captions are the lesson's <track> elements below (FR-015); the rule cannot see a .map()
        // eslint-disable-next-line jsx-a11y/media-has-caption
        <video
          ref={videoRef}
          className="absolute inset-0 size-full object-contain"
          playsInline
          preload="metadata"
          poster={posterSrc}
          onClick={toggle}
          aria-hidden="true"
        >
          {playable.captions.map((track) => (
            <track key={track.language} kind="captions" src={track.src} srcLang={track.language} label={track.label} />
          ))}
        </video>
      )}
      {isYouTube && (
        <button type="button" tabIndex={-1} aria-hidden="true" className="absolute inset-0" onClick={toggle} />
      )}

      {overlay && (
        <div className="video-caption pointer-events-none absolute inset-x-4 bottom-20 flex justify-center">
          <span className="whitespace-pre-line">{overlay.text}</span>
        </div>
      )}

      {(state === "loading" || state === "buffering") && !error && (
        <div className="pointer-events-none absolute inset-0 grid place-items-center" aria-hidden="true">
          <span className="size-12 animate-spin rounded-full border-4 border-on-video/30 border-t-on-video motion-reduce:animate-none" />
        </div>
      )}

      {error && (
        <div role="alert" className="absolute inset-0 grid place-items-center bg-video/80 p-6 text-center">
          <div className="max-w-sm space-y-4">
            <p>{error === "unavailable" ? labels.unavailable : labels.error}</p>
            {error !== "unavailable" && (
              <button
                type="button"
                className="rounded-md bg-on-video px-4 py-2 font-semibold text-video"
                onClick={() => {
                  setError(null);
                  setState("loading");
                  setAttempt((value) => value + 1);
                }}
              >
                {labels.retry}
              </button>
            )}
          </div>
        </div>
      )}

      {(state === "paused" || state === "ended") && !error && (
        <button
          type="button"
          onClick={toggle}
          aria-label={state === "ended" ? labels.replay : labels.play}
          className="absolute inset-0 m-auto grid size-16 place-items-center rounded-full bg-video/60 hover:bg-video/75"
        >
          {state === "ended" ? (
            <RotateCcw aria-hidden="true" className="size-8" />
          ) : (
            <Play aria-hidden="true" className="size-8" />
          )}
        </button>
      )}

      <div
        className={`video-controls absolute inset-x-0 bottom-0 bg-gradient-to-t from-video/85 to-transparent px-3 pt-10 pb-2 transition-opacity motion-reduce:transition-none ${
          showControls
            ? "opacity-100"
            : "pointer-events-none opacity-0 group-focus-within:pointer-events-auto group-focus-within:opacity-100"
        }`}
      >
        <div className="relative h-6" onPointerMove={hoverAt} onPointerLeave={() => setHover(null)}>
          {hover && duration > 0 && (
            <div
              className="pointer-events-none absolute bottom-7 z-10 -translate-x-1/2 rounded-md bg-video/90 p-1 text-center text-xs"
              style={{ left: Math.max(48, hover.x) }}
              aria-hidden="true"
            >
              {hoverThumb && (
                <span
                  className="mb-1 block"
                  style={{
                    width: hoverThumb.w,
                    height: hoverThumb.h,
                    backgroundImage: `url(${hoverThumb.url})`,
                    backgroundPosition: `-${hoverThumb.x}px -${hoverThumb.y}px`,
                  }}
                />
              )}
              {hoverMarker && <span className="block max-w-40 truncate font-semibold">{hoverMarker.label}</span>}
              <span>{formatClock(hover.time, withHours)}</span>
            </div>
          )}
          <input
            type="range"
            className="video-seek absolute inset-x-0 top-1/2 w-full -translate-y-1/2"
            min={0}
            max={Math.max(1, Math.floor(duration))}
            step={1}
            value={Math.min(Math.floor(shown), Math.max(1, Math.floor(duration)))}
            aria-label={labels.seek}
            aria-valuetext={fmt(labels.seekValue, { current: formatClock(shown, withHours), total })}
            onChange={(event) => setScrub(Number(event.target.value))}
            onPointerUp={commitScrub}
            onKeyUp={commitScrub}
            onBlur={commitScrub}
            style={{ "--progress": `${duration ? (shown / duration) * 100 : 0}%` } as React.CSSProperties}
          />
          {duration > 0 &&
            markers
              .filter((marker) => marker.time > 0 && marker.time < duration)
              .map((marker) => (
                <span
                  key={marker.time}
                  aria-hidden="true"
                  data-marker={marker.time}
                  className="video-marker pointer-events-none absolute top-1/2 h-2 w-1 -translate-y-1/2 rounded-sm"
                  style={{ insetInlineStart: `${(marker.time / duration) * 100}%` }}
                />
              ))}
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            className="video-control"
            aria-label={playing ? labels.pause : labels.play}
            onClick={toggle}
          >
            {playing ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}
          </button>
          <button
            type="button"
            className="video-control"
            aria-label={labels.skipBack}
            onClick={() => seekTo(current - 10, true)}
          >
            <RotateCcw aria-hidden="true" />
          </button>
          <button
            type="button"
            className="video-control"
            aria-label={labels.skipForward}
            onClick={() => seekTo(current + 10, true)}
          >
            <RotateCw aria-hidden="true" />
          </button>
          {supports?.volume !== false && playable.has_audio && (
            <div className="flex items-center">
              <button
                type="button"
                className="video-control"
                aria-label={muted ? labels.unmute : labels.mute}
                onClick={toggleMute}
              >
                {muted || volume === 0 ? <VolumeX aria-hidden="true" /> : <Volume2 aria-hidden="true" />}
              </button>
              <input
                type="range"
                className="video-volume hidden w-20 sm:block"
                min={0}
                max={1}
                step={0.05}
                value={muted ? 0 : volume}
                aria-label={labels.volume}
                aria-valuetext={`${Math.round((muted ? 0 : volume) * 100)}%`}
                onChange={(event) => changeVolume(Number(event.target.value))}
                style={{ "--progress": `${(muted ? 0 : volume) * 100}%` } as React.CSSProperties}
              />
            </div>
          )}
          <span className="ms-2 text-sm tabular-nums" aria-hidden="true">
            {formatClock(shown, withHours)} / {total}
          </span>
          <span className="flex-1" />
          <Menu
            label={labels.speed}
            icon={<Gauge aria-hidden="true" />}
            valueLabel={rate === 1 ? labels.normal : fmt(labels.speedValue, { rate })}
            current={rate}
            options={SPEEDS.map((value) => ({
              value,
              label: value === 1 ? labels.normal : fmt(labels.speedValue, { rate: value }),
            }))}
            onSelect={changeRate}
            onOpenChange={setMenuOpen}
          />
          {supports?.quality && (
            <Menu
              label={labels.quality}
              icon={<Settings2 aria-hidden="true" />}
              valueLabel={qualityOptions.find((option) => option.value === quality)?.label}
              current={quality}
              options={qualityOptions}
              onSelect={(value) => {
                provider.current?.setQuality(value);
                setQuality(value);
              }}
              onOpenChange={setMenuOpen}
            />
          )}
          {playable.captions.length > 0 && (
            <Menu
              label={labels.captions}
              icon={<Captions aria-hidden="true" />}
              valueLabel={playable.captions.find((track) => track.language === captions)?.label ?? labels.captionsOff}
              current={captions ?? ""}
              options={[
                { value: "", label: labels.captionsOff },
                ...playable.captions.map((track) => ({ value: track.language, label: track.label })),
              ]}
              onSelect={(value) => changeCaptions(value || null)}
              onOpenChange={setMenuOpen}
            />
          )}
          {supports?.pip && (
            <button
              type="button"
              className="video-control"
              aria-label={labels.pip}
              onClick={() => void provider.current?.togglePip().catch(() => undefined)}
            >
              <PictureInPicture2 aria-hidden="true" />
            </button>
          )}
          <button
            type="button"
            className="video-control hidden sm:grid"
            aria-label={labels.shortcuts}
            onClick={() => setHelp(true)}
          >
            <Keyboard aria-hidden="true" />
          </button>
          <button
            type="button"
            className="video-control"
            aria-label={fullscreen ? labels.exitFullscreen : labels.fullscreen}
            onClick={toggleFullscreen}
          >
            {fullscreen ? <Minimize aria-hidden="true" /> : <Maximize aria-hidden="true" />}
          </button>
        </div>
      </div>

      {help && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={labels.shortcuts}
          className="absolute inset-0 z-30 overflow-y-auto bg-video/90 p-6 text-sm"
        >
          <h2 className="mb-3 text-base font-semibold">{labels.shortcuts}</h2>
          <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2">
            {(
              [
                ["Space / K", labels.keyPlay],
                ["J / L", labels.keySkip],
                ["← / →", labels.keyArrows],
                ["↑ / ↓", labels.keyVolume],
                ["M", labels.keyMute],
                ["C", labels.keyCaptions],
                ["F", labels.keyFullscreen],
                ["< / >", labels.keySpeed],
                ["0–9", labels.keyJump],
                ["?", labels.keyHelp],
              ] as const
            ).map(([keys, text]) => (
              <div key={keys} className="contents">
                <dt>
                  <kbd className="rounded bg-on-video/15 px-1.5 py-0.5 font-mono">{keys}</kbd>
                </dt>
                <dd>{text}</dd>
              </div>
            ))}
          </dl>
          <button
            ref={closeHelp}
            type="button"
            className="mt-6 rounded-md bg-on-video px-4 py-2 font-semibold text-video"
            onClick={() => {
              setHelp(false);
              root.current?.focus();
            }}
          >
            {labels.close}
          </button>
        </div>
      )}

      <p aria-live="polite" className="sr-only">
        {announcement}
      </p>
    </div>
  );
}
