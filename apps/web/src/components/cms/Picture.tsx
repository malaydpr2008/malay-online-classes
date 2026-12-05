import { preload } from "react-dom";
import type { CmsImage } from "@/lib/cms";

/**
 * A CMS image as <picture> with AVIF/WebP sources and explicit dimensions (no layout shift).
 * No next/image: its client runtime would ship to every page that shows a CMS image (research R13).
 * A priority image is announced in <head>: otherwise the browser finds it far down the HTML, after the
 * scripts have taken every connection (/hi/courses: the <img> sits about 25 KB after the first script).
 */
export function Picture({
  image,
  sizes,
  priority = false,
  fill = false,
  className = "",
}: {
  image: CmsImage;
  sizes: string;
  priority?: boolean;
  /** Cover the positioned parent (a Section's background photo, slice 018a) instead of flowing at its own size. */
  fill?: boolean;
  className?: string;
}) {
  if (priority) {
    const best = image.sources[0]; // sources are ordered best format first; a browser without it skips the hint
    preload(image.src, {
      as: "image",
      fetchPriority: "high",
      ...(best && { imageSrcSet: best.srcset, imageSizes: sizes, type: best.type }),
    });
  }
  return (
    <picture>
      {image.sources.map((source) => (
        <source key={source.type} type={source.type} srcSet={source.srcset} sizes={sizes} />
      ))}
      <img
        src={image.src}
        width={image.width}
        height={image.height}
        alt={image.alt}
        loading={priority ? "eager" : "lazy"}
        fetchPriority={priority ? "high" : undefined}
        decoding="async"
        className={`${fill ? "absolute inset-0 h-full w-full object-cover" : "h-auto max-w-full"} ${className}`.trim()}
      />
    </picture>
  );
}
