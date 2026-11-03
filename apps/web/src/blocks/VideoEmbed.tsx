import { Play } from "lucide-react";
import { useTranslations } from "next-intl";
import { Picture } from "@/components/cms/Picture";
import { formatClock } from "@/lib/video/time";
import type { BlockProps } from "./types";

/**
 * #14 Video embed — click-to-load: no player, third-party script or iframe until the visitor plays it.
 * The shell script swaps the poster link for an iframe on click (`data-enhance="video"`, 002 R16):
 * YouTube links play YouTube's privacy-enhanced player; library videos play our player in the embed
 * page (004 research R7), so no client component reaches this (home) route.
 */
export function VideoEmbed({ value, id, locale }: BlockProps<"video">) {
  const t = useTranslations("blocks.video");
  const elementId = `video-${id.replace(/[^\w-]/g, "-")}`;
  const poster = value.poster;

  if (value.provider === "library") {
    if (!value.embed_url) return null; // the video is not ready yet
    const page = `${value.embed_url}?locale=${locale}`;
    return (
      <figure className="mx-auto max-w-3xl">
        {/* without JavaScript this opens the embed page */}
        <a
          id={elementId}
          href={page}
          data-enhance="video"
          data-video-src={`${page}&autoplay=1`}
          data-video-title={value.title}
          aria-label={t("play", { title: value.title })}
          className="group relative block overflow-hidden rounded-xl bg-video"
          style={{ aspectRatio: String(value.aspect_ratio) }}
        >
          {poster && (
            <Picture
              image={{ ...poster, alt: "" }}
              sizes="(min-width: 768px) 768px, 100vw"
              className="size-full object-cover"
            />
          )}
          <span className="absolute inset-0 grid place-items-center">
            <span className="grid size-16 place-items-center rounded-full bg-accent text-on-accent shadow-lg transition-transform duration-[var(--duration-base)] group-hover:scale-110 motion-reduce:transition-none">
              <Play aria-hidden="true" className="ms-1 size-7 fill-current" />
            </span>
          </span>
          {value.duration_seconds ? (
            <span className="absolute end-3 bottom-3 rounded bg-video/80 px-2 py-0.5 text-sm text-on-video tabular-nums">
              {formatClock(value.duration_seconds)}
            </span>
          ) : null}
        </a>
        <figcaption className="mt-3 text-sm text-muted">{value.caption || value.title}</figcaption>
      </figure>
    );
  }

  if (!value.video_id) return null;
  const watchUrl = `https://www.youtube.com/watch?v=${value.video_id}`;
  return (
    <figure className="mx-auto max-w-3xl">
      {/* without JavaScript this is simply a link to the video on YouTube */}
      <a
        id={elementId}
        href={watchUrl}
        data-enhance="video"
        data-video-src={`https://www.youtube-nocookie.com/embed/${value.video_id}?autoplay=1&rel=0`}
        data-video-title={value.title}
        aria-label={t("play", { title: value.title })}
        className="group relative block overflow-hidden rounded-xl bg-surface-2"
      >
        {/* eslint-disable-next-line @next/next/no-img-element -- poster rendition or YouTube thumbnail */}
        <img
          src={poster ? poster.src : `https://i.ytimg.com/vi/${value.video_id}/hqdefault.jpg`}
          srcSet={poster?.sources.find((s) => s.type === "image/webp")?.srcset}
          sizes="(min-width: 768px) 768px, 100vw"
          width={poster ? poster.width : 480}
          height={poster ? poster.height : 360}
          alt=""
          loading="lazy"
          decoding="async"
          className="aspect-video w-full object-cover"
        />
        <span className="absolute inset-0 grid place-items-center">
          <span className="grid size-16 place-items-center rounded-full bg-accent text-on-accent shadow-lg transition-transform duration-[var(--duration-base)] group-hover:scale-110">
            <Play aria-hidden="true" className="ms-1 size-7 fill-current" />
          </span>
        </span>
      </a>
      <figcaption className="mt-3 flex flex-wrap items-baseline justify-between gap-2 text-sm text-muted">
        <span>{value.caption || value.title}</span>
        <a
          href={watchUrl}
          rel="noopener noreferrer"
          className="inline-flex min-h-11 items-center underline decoration-accent underline-offset-4 hover:text-text"
        >
          {t("watchOnYouTube")}
        </a>
      </figcaption>
    </figure>
  );
}
