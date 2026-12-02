import type { CSSProperties } from "react";
import type { BlockProps } from "./types";
import { SectionHeading } from "@/components/ui/section-heading";

/** #5 Stats counter. The count-up is CSS only (globals.css `.stat-count`); assistive tech reads the value. */
export function StatsCounter({ value }: BlockProps<"stats">) {
  return (
    <div>
      {value.heading && <SectionHeading title={value.heading} align="center" className="mb-8" />}
      <dl className="grid grid-cols-2 gap-6 text-center md:auto-cols-fr md:grid-flow-col md:grid-cols-none">
        {value.items.map((stat, i) => (
          <div key={i} className="flex flex-col-reverse gap-1">
            <dt className="text-sm font-medium text-muted md:text-base">{stat.label}</dt>
            <dd className="text-4xl font-extrabold text-text tabular-nums md:text-5xl">
              <span aria-hidden="true">
                {stat.prefix}
                {/* the final width is reserved, so counting up from 0 never shifts the layout */}
                <span
                  className="stat-count inline-block text-end"
                  style={
                    {
                      "--stat-value": stat.value ?? 0,
                      minWidth: `${String(stat.value ?? 0).length}ch`,
                    } as CSSProperties
                  }
                />
                {stat.suffix}
              </span>
              <span className="sr-only">
                {stat.prefix}
                {stat.value}
                {stat.suffix}
              </span>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
