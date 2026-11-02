import { Picture } from "@/components/cms/Picture";
import type { BlockProps } from "./types";

/** #15 Quote / Pull quote. */
export function Quote({ value }: BlockProps<"quote">) {
  const pull = value.style === "pull";
  return (
    <figure className={pull ? "mx-auto max-w-3xl text-center" : "max-w-3xl border-s-4 border-accent ps-6"}>
      <blockquote className={pull ? "text-2xl font-semibold text-text md:text-3xl" : "text-lg text-text italic"}>
        <p>{pull ? `“${value.text}”` : value.text}</p>
      </blockquote>
      {(value.author || value.role) && (
        <figcaption className={`mt-4 flex items-center gap-3 ${pull ? "justify-center" : ""}`}>
          {value.avatar && <Picture image={value.avatar} sizes="48px" className="size-12 rounded-full object-cover" />}
          <span className="text-start">
            {value.author && <span className="block font-semibold text-text">{value.author}</span>}
            {value.role && <span className="block text-sm text-muted">{value.role}</span>}
          </span>
        </figcaption>
      )}
    </figure>
  );
}
