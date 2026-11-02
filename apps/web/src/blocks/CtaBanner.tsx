import { CtaButton } from "@/components/cms/CmsLink";
import { Picture } from "@/components/cms/Picture";
import type { BlockProps } from "./types";

const CARD = {
  simple: "border border-border bg-surface",
  "with-image": "border border-border bg-surface",
  gradient: "block-brand block-gradient bg-bg",
} as const;

/** #23 CTA banner — a card with up to two buttons; the gradient variant is a self-contained brand card. */
export function CtaBanner({ value }: BlockProps<"cta_banner">) {
  const image = value.variant === "with-image" ? value.image : null;
  return (
    <div
      className={`grid items-center gap-8 overflow-hidden rounded-xl p-8 text-text shadow-md md:p-12 ${CARD[value.variant]} ${image ? "md:grid-cols-[3fr_2fr]" : ""}`}
    >
      <div className={image ? "" : "md:flex md:items-center md:justify-between md:gap-10"}>
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold text-text md:text-3xl">{value.title}</h2>
          {value.body && <p className="mt-3 text-lg text-muted">{value.body}</p>}
        </div>
        {value.buttons.length > 0 && (
          <div className="mt-6 flex shrink-0 flex-col gap-3 sm:flex-row md:mt-0">
            {value.buttons.map((cta) => (
              <CtaButton key={cta.link.href} cta={cta} />
            ))}
          </div>
        )}
      </div>
      {image && <Picture image={image} sizes="(min-width: 768px) 40vw, 100vw" className="w-full rounded-lg" />}
    </div>
  );
}
