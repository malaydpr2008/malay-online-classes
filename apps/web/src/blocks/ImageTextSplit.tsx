import { CtaButton } from "@/components/cms/CmsLink";
import { Picture } from "@/components/cms/Picture";
import { RichText } from "@/components/cms/RichText";
import type { BlockProps } from "./types";

/** #12 Image + text split — image left or right on desktop, stacked on mobile. */
export function ImageTextSplit({ value, nested }: BlockProps<"image_text">) {
  return (
    <div className={`grid items-center gap-8 ${nested ? "" : "md:grid-cols-2 md:gap-12"}`}>
      {value.image && (
        <Picture
          image={value.image}
          sizes={nested ? "(min-width: 768px) 33vw, 100vw" : "(min-width: 768px) 50vw, 100vw"}
          className={`w-full rounded-xl shadow-md ${value.image_position === "right" && !nested ? "md:order-last" : ""}`}
        />
      )}
      <div>
        {value.eyebrow && <p className="text-sm font-semibold tracking-wide text-muted uppercase">{value.eyebrow}</p>}
        <h2 className={`${value.eyebrow ? "mt-2" : ""} text-2xl font-bold text-text md:text-3xl`}>{value.title}</h2>
        {value.body && <RichText html={value.body} className="mt-4 text-muted" />}
        {value.cta && (
          <div className="mt-6">
            <CtaButton cta={value.cta} size="md" />
          </div>
        )}
      </div>
    </div>
  );
}
