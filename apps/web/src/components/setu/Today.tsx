"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import { getToday, type Today as TodayAnswer } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, useProblem } from "./parts";

/** `/institute/work/{slug}/today`: the batches with class today, marked or not (026 US3, research R6). */
export function Today() {
  const t = useTranslations("setu.attendance");
  const problem = useProblem();
  const { institute } = useInstitute();
  const slug = institute.slug;
  const [found, setFound] = useState<TodayAnswer | string | null>(null);

  useEffect(() => {
    void getToday(slug).then((answer) => setFound(answer.data ?? problem(answer)));
  }, [slug, problem]);

  if (found === null) return <Loading />;
  if (typeof found === "string") return <Alert variant="warning">{found}</Alert>;
  return (
    <Part title={t("today")} intro={t("todayIntro")}>
      {found.rows.length === 0 ? (
        <p className="text-muted">{t("noClass")}</p>
      ) : (
        <ul className="max-w-2xl space-y-3" data-testid="setu-today">
          {found.rows.map(({ batch, students, marked, absent }) => (
            <li key={batch.id}>
              <Link
                href={`/institute/work/${slug}/batches/${batch.id}`}
                prefetch={false}
                className={cardClasses({ className: "block min-h-11 space-y-1 p-5 hover:border-accent" })}
              >
                <span className="flex flex-wrap items-center justify-between gap-3">
                  <span className="text-lg font-semibold break-words text-text">{batch.name}</span>
                  {marked ? (
                    <Badge variant="success">{t("marked", { absent })}</Badge>
                  ) : (
                    <Badge variant="warning">{t("notMarked")}</Badge>
                  )}
                </span>
                <span className="block text-text">
                  {batch.course_name} · {batch.starts} – {batch.ends}
                  {batch.room ? ` · ${batch.room}` : ""}
                </span>
                <span className="block text-sm text-muted">{t("students", { count: students })}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Part>
  );
}
