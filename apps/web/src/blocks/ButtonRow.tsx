import { CtaButton } from "@/components/cms/CmsLink";
import type { BlockProps } from "./types";

const ALIGN = { start: "justify-start", center: "justify-center", end: "justify-end" } as const;

/** #40 Button row — one to three buttons on their own (slice 018a); they wrap on narrow screens. */
export function ButtonRow({ value }: BlockProps<"button_row">) {
  return (
    <div className={`flex flex-wrap items-center gap-3 ${ALIGN[value.align]}`}>
      {value.buttons.map((cta, i) => (
        <CtaButton key={`${i}-${cta.link.href}`} cta={cta} />
      ))}
    </div>
  );
}
