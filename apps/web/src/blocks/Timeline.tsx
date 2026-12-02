import { Circle, CircleCheck, CircleDot } from "lucide-react";
import { useTranslations } from "next-intl";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";

const STATUS = {
  done: { Icon: CircleCheck, className: "text-success" },
  in_progress: { Icon: CircleDot, className: "text-accent" },
  planned: { Icon: Circle, className: "text-muted" },
} as const;

/** #11 Timeline / Goals — status is an icon plus a text label (never colour alone). */
export function Timeline({ value }: BlockProps<"timeline">) {
  const t = useTranslations("blocks.timeline");
  const horizontal = value.variant === "horizontal";
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      <ol
        className={
          horizontal
            ? "grid gap-6 md:auto-cols-fr md:grid-flow-col md:gap-4 md:border-t-2 md:border-border md:pt-6"
            : "ms-3 space-y-8 border-s-2 border-border ps-8"
        }
      >
        {value.items.map((item, i) => {
          const { Icon, className } = STATUS[item.status];
          return (
            <li key={i} className="relative text-text">
              <Icon
                aria-hidden="true"
                className={`absolute size-6 rounded-full bg-bg ${className} ${horizontal ? "start-0 -top-9 hidden md:block" : "-start-[2.95rem] top-0"}`}
              />
              {item.date_label && <p className="text-sm font-semibold text-muted">{item.date_label}</p>}
              <h3 className="text-lg font-semibold text-text">{item.title}</h3>
              <p className={`mt-1 inline-flex items-center gap-1.5 text-sm font-medium ${className}`}>
                <Icon aria-hidden="true" className={`size-4 ${horizontal ? "md:hidden" : "hidden"}`} />
                <span className="text-text">{t(item.status)}</span>
              </p>
              {item.body && <p className="mt-2 text-muted">{item.body}</p>}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
