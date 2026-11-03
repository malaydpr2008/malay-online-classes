import type { BlockProps } from "./types";

/** #3 Heading + intro — section starter. */
export function HeadingIntro({ value }: BlockProps<"heading">) {
  const Heading = value.level;
  const centered = value.align === "center";
  return (
    <div className={centered ? "mx-auto max-w-3xl text-center" : "max-w-3xl"}>
      {value.eyebrow && <p className="text-sm font-semibold tracking-wide text-muted uppercase">{value.eyebrow}</p>}
      <Heading
        className={`${value.eyebrow ? "mt-2" : ""} font-bold text-text ${Heading === "h2" ? "text-3xl md:text-4xl" : "text-2xl md:text-3xl"}`}
      >
        {value.title}
      </Heading>
      {value.subtitle && <p className="mt-4 text-lg text-muted">{value.subtitle}</p>}
    </div>
  );
}
