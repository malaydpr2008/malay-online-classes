import { Heart } from "lucide-react";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";
import { cardClasses } from "@/components/ui/card";
import { CARD_VARIANT } from "./card-style";

/** "2026-11" → "November 2026" / "नवंबर 2026" (a fixed day, so no time zone can shift the month). */
function monthLabel(month: string, locale: string): string {
  const [year, monthNumber] = month.split("-").map(Number);
  if (!year || !monthNumber) return month;
  return new Intl.DateTimeFormat(locale === "hi" ? "hi-IN" : "en-IN", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year, monthNumber - 1, 15)));
}

/**
 * #35 Supporters wall (slice 009, research R10): donors who asked to be shown and whom an Admin
 * approved. The API sends only a name, a message and a month: never an amount. Nothing to show,
 * nothing rendered.
 */
export function SupportersWall({ value, locale }: BlockProps<"supporters_wall">) {
  if (!value.entries.length) return null;
  return (
    <div data-testid="supporters-wall">
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {value.entries.map((entry, i) => (
          <li key={i} className={cardClasses({ variant: CARD_VARIANT[value.card_style], className: "p-5" })}>
            <p className="flex items-center gap-2 font-semibold text-text">
              <Heart aria-hidden="true" className="size-4 shrink-0 text-accent" />
              {entry.name}
            </p>
            {entry.message && <p className="mt-2 text-text">{entry.message}</p>}
            <p className="mt-3 text-sm text-muted">{monthLabel(entry.month, locale)}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}
