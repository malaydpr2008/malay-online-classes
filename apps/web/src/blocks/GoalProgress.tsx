import { CircleCheck } from "lucide-react";
import { useTranslations } from "next-intl";
import { formatPaise } from "@/lib/money";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";
import { cardClasses } from "@/components/ui/card";
import { CARD_VARIANT } from "./card-style";

/**
 * #25 Impact / goal progress (slice 009, research R11). Amounts and the percentage come from the API;
 * the bar is a labelled progressbar and the numbers are always written out (never colour alone).
 */
export function GoalProgress({ value }: BlockProps<"goal_progress">) {
  const t = useTranslations("blocks.goals");
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} className="mb-8" />}
      <ul className={`grid gap-5 ${value.goals.length > 1 ? "md:grid-cols-2" : ""}`}>
        {value.goals.map((goal, i) => {
          const raised = t("raised", {
            current: formatPaise(goal.current_paise),
            target: formatPaise(goal.target_paise),
          });
          const percent = t("percent", { percent: goal.percent });
          return (
            <li key={i} className={cardClasses({ variant: CARD_VARIANT[value.card_style], className: "p-6" })}>
              <h3 className="text-lg font-semibold text-text">{goal.title}</h3>
              {goal.description && <p className="mt-1 text-muted">{goal.description}</p>}
              <div
                role="progressbar"
                aria-label={goal.title}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={Math.min(goal.percent, 100)}
                aria-valuetext={`${raised} (${percent})`}
                className="mt-4 h-3 overflow-hidden rounded-full bg-surface-2"
              >
                <div
                  className={`h-full rounded-full ${goal.reached ? "bg-success" : "bg-accent"}`}
                  style={{ width: `${Math.min(goal.percent, 100)}%` }}
                />
              </div>
              <p className="mt-3 flex flex-wrap items-baseline justify-between gap-2">
                <span className="font-semibold text-text">{raised}</span>
                <span className="text-sm text-muted">{percent}</span>
              </p>
              {goal.reached && (
                <p className="mt-2 flex items-center gap-2 text-sm font-semibold text-success">
                  <CircleCheck aria-hidden="true" className="size-4" />
                  {t("reached")}
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
