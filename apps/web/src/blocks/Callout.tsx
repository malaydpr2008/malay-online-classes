import { CircleAlert, GraduationCap, Info, Lightbulb, TriangleAlert } from "lucide-react";
import { useTranslations } from "next-intl";
import { RichText } from "@/components/cms/RichText";
import type { BlockProps } from "./types";

const KIND = {
  note: { Icon: Info, className: "border-border bg-surface-2" },
  tip: { Icon: Lightbulb, className: "border-success/50 bg-success/10" },
  warning: { Icon: TriangleAlert, className: "border-warning/50 bg-warning/10" },
  important: { Icon: CircleAlert, className: "border-danger/50 bg-danger/10" },
  "exam-tip": { Icon: GraduationCap, className: "border-accent bg-accent-soft" },
} as const;

/** #16 Callout — the kind is an icon plus a visible label, not colour alone. */
export function Callout({ value }: BlockProps<"callout">) {
  const t = useTranslations("blocks.callout");
  const { Icon, className } = KIND[value.kind];
  return (
    <div
      role="note"
      aria-label={t(value.kind)}
      className={`flex gap-4 rounded-lg border-s-4 p-5 text-text ${className}`}
    >
      <Icon aria-hidden="true" className="mt-0.5 size-5 shrink-0" />
      <div>
        <p className="font-semibold text-text">
          {t(value.kind)}
          {value.title && <span className="font-normal">: {value.title}</span>}
        </p>
        <RichText html={value.body} className="mt-2" />
      </div>
    </div>
  );
}
