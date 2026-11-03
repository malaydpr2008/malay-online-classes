import type { CmsImage } from "@/lib/cms";

/**
 * A CMS image as <picture> with AVIF/WebP sources and explicit dimensions (no layout shift).
 * No next/image: its client runtime would ship to every page that shows a CMS image (research R13).
 */
export function Picture({
  image,
  sizes,
  priority = false,
  className = "",
}: {
  image: CmsImage;
  sizes: string;
  priority?: boolean;
  className?: string;
}) {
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
        className={`h-auto max-w-full ${className}`.trim()}
      />
    </picture>
  );
}
