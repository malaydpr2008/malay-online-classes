import { Sparkles } from "lucide-react";
import { CtaButton } from "@/components/cms/CmsLink";
import { Picture } from "@/components/cms/Picture";
import type { BlockProps } from "./types";

/** #1 Hero. Server-rendered; the headline (text) is the LCP element, the image loads with high priority. */
export function Hero({ value, index }: BlockProps<"hero">) {
  const Heading = index === 0 ? "h1" : "h2";
  const centered = value.variant === "centered";
  const image = value.variant === "split-image" ? value.image : null;
  const buttons = [value.primary_cta, value.secondary_cta].filter((cta) => cta !== null);

  return (
    <div className={image ? "grid items-center gap-10 md:grid-cols-2" : ""}>
      <div className={centered ? "mx-auto max-w-3xl text-center" : "max-w-3xl"}>
        {value.eyebrow && (
          <p className="inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 text-sm font-medium text-muted shadow-sm">
            <Sparkles aria-hidden="true" className="size-4 text-accent" />
            {value.eyebrow}
          </p>
        )}
        <Heading className="mt-6 text-4xl font-extrabold tracking-heading text-text md:text-5xl">{value.title}</Heading>
        {value.subtitle && <p className="mt-5 text-lg text-muted md:text-xl">{value.subtitle}</p>}
        {buttons.length > 0 && (
          <div className={`mt-8 flex flex-col gap-3 sm:flex-row ${centered ? "sm:justify-center" : ""}`}>
            {buttons.map((cta) => (
              <CtaButton key={cta.link.href} cta={cta} />
            ))}
          </div>
        )}
      </div>
      {image && (
        <Picture
          image={image}
          priority={index === 0}
          sizes="(min-width: 768px) 50vw, 100vw"
          className="w-full rounded-xl shadow-lg"
        />
      )}
    </div>
  );
}

/** The gradient mesh covers the whole section, not just the content column. */
export function heroFrameClass(value: BlockProps<"hero">["value"]): string {
  return value.variant === "gradient-mesh" ? "hero-mesh" : "";
}
