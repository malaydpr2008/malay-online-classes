import { ChevronDown } from "lucide-react";
import { htmlToText, RichText } from "@/components/cms/RichText";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";

/** #20 Accordion / FAQ — native <details> (keyboard and screen-reader support with no JS) + FAQPage JSON-LD. */
export function Accordion({ value }: BlockProps<"faq">) {
  const jsonLd = value.faq_schema
    ? JSON.stringify({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        mainEntity: value.items.map((item) => ({
          "@type": "Question",
          name: item.question,
          acceptedAnswer: { "@type": "Answer", text: htmlToText(item.answer) },
        })),
      }).replace(/</g, "\\u003c")
    : null;

  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      <div className="space-y-3">
        {value.items.map((item, i) => (
          <details key={i} className="group rounded-lg border border-border bg-surface text-text shadow-sm">
            <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 font-semibold [&::-webkit-details-marker]:hidden">
              {item.question}
              <ChevronDown
                aria-hidden="true"
                className="size-5 shrink-0 text-muted transition-transform duration-[var(--duration-base)] group-open:rotate-180"
              />
            </summary>
            <div className="px-5 pb-5">
              <RichText html={item.answer} className="text-muted" />
            </div>
          </details>
        ))}
      </div>
      {jsonLd && <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd }} />}
    </div>
  );
}
