import "server-only";
import type { Schemas } from "@moc/api-client";
import type { Locale } from "@/i18n/routing";

type Hours = Schemas["Hours"];

// Times are Indian wall-clock times ("10:00"); they're formatted as UTC so the server's own time
// zone never shifts them. 2024-01-01 was a Monday, so ISO weekday d is 2024-01-d.
const TAG: Record<Locale, string> = { en: "en-IN", hi: "hi-IN" };

function time(value: string, locale: Locale): string {
  const [hour = 0, minute = 0] = value.split(":").map(Number);
  const format = new Intl.DateTimeFormat(TAG[locale], {
    hour: "numeric",
    ...(minute ? { minute: "2-digit" } : {}),
    // Hindi: "सुबह 10 बजे" reads naturally; "10 am" is the English form
    ...(locale === "hi" ? { dayPeriod: "short" } : {}),
    timeZone: "UTC",
  });
  const text = format.format(new Date(Date.UTC(2024, 0, 1, hour, minute)));
  return locale === "hi" ? `${text} बजे` : text;
}

function weekday(day: number, locale: Locale): string {
  return new Intl.DateTimeFormat(TAG[locale], { weekday: "short", timeZone: "UTC" }).format(
    new Date(Date.UTC(2024, 0, day)),
  );
}

/** Consecutive ISO weekdays collapse to ranges ("Mon–Sat"); gaps give a list ("Mon–Wed, Fri"). */
function days(list: number[], locale: Locale, everyDay: string): string {
  const sorted = [...new Set(list)].filter((day) => day >= 1 && day <= 7).sort((a, b) => a - b);
  if (sorted.length === 7) return everyDay;
  const runs: number[][] = [];
  for (const day of sorted) {
    const run = runs.at(-1);
    if (run && run.at(-1) === day - 1) run.push(day);
    else runs.push([day]);
  }
  return runs
    .map((run) =>
      run.length === 1 ? weekday(run[0]!, locale) : `${weekday(run[0]!, locale)}–${weekday(run.at(-1)!, locale)}`,
    )
    .join(", ");
}

/** "10 am – 8 pm · Mon–Sat" / "सुबह 10 बजे – रात 8 बजे · सोम–शनि" (016 research R5). Server only. */
export function formatHours(hours: Hours, locale: Locale, everyDay: string): string {
  const range = `${time(hours.opens, locale)} – ${time(hours.closes, locale)}`;
  const open = days(hours.days, locale, everyDay);
  return open ? `${range} · ${open}` : range;
}
