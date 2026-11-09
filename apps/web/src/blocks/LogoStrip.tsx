import { useTranslations } from "next-intl";
import type { BlockProps } from "./types";

/**
 * #30 Logo / partner strip (slice 009, research R12). Greyscale until hover or keyboard focus, always in
 * colour on touch screens (`logo-mono` in globals.css). Small renditions with fixed boxes (no layout
 * shift); a linked logo opens the partner's site in a new tab and says so to screen readers.
 */
export function LogoStrip({ value }: BlockProps<"logo_strip">) {
  const t = useTranslations("blocks.logos");
  if (!value.logos.length) return null;
  return (
    <div>
      {value.heading && (
        <h2 className="mb-6 text-center text-xl font-semibold text-muted md:text-2xl">{value.heading}</h2>
      )}
      <ul className="flex flex-wrap items-center justify-center gap-x-10 gap-y-6">
        {value.logos.map((logo, i) => {
          const img = (
            // eslint-disable-next-line @next/next/no-img-element -- CMS renditions, explicit size
            <img
              src={logo.image.src}
              srcSet={logo.image.sources.find((s) => s.type === "image/webp")?.srcset}
              sizes="160px"
              width={logo.image.width}
              height={logo.image.height}
              alt={logo.alt}
              loading="lazy"
              decoding="async"
              className="h-12 w-auto max-w-40 object-contain logo-mono md:h-14"
            />
          );
          return (
            <li key={i}>
              {logo.url ? (
                <a
                  href={logo.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-11 items-center rounded-md"
                >
                  {img}
                  <span className="sr-only">{t("opensNewTab")}</span>
                </a>
              ) : (
                img
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
