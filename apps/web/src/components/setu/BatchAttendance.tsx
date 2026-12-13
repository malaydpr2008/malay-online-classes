"use client";

import { useLocale, useTranslations } from "next-intl";
import { useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Link } from "@/i18n/navigation";
import { attendanceFileAddress, attendancePdfAddress, type ClassDay, getDay, saveDay } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, Said, useChange, useDay } from "./parts";

/** Today in India, as the date field wants it. */
function todayInIndia(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(new Date());
}

/**
 * `/institute/work/{slug}/batches/{id}`: attendance of one batch (026 US3). Everybody starts as present, one tap marks a student
 * absent, one Save keeps the day. When the network fails the taps stay, and Save can be pressed again.
 */
export function BatchAttendance({ id }: { id: number }) {
  const t = useTranslations("setu.attendance");
  const locale = useLocale();
  const day = useDay();
  const { institute, reload, isHead, isDesk } = useInstitute();
  const slug = institute.slug;
  const [date, setDate] = useState(todayInIndia);
  const [found, setFound] = useState<ClassDay | "gone" | null>(null);
  const [absent, setAbsent] = useState<Set<number>>(new Set());
  const [pending, setPending] = useState(false);
  const [month, setMonth] = useState(() => todayInIndia().slice(0, 7));

  const show = useCallback((answer: ClassDay) => {
    setFound(answer);
    setAbsent(new Set(answer.students.filter((line) => line.present === false).map((line) => line.id)));
  }, []);
  const load = useCallback(
    () => getDay(slug, id, date).then(({ data }) => (data ? show(data) : setFound("gone"))),
    [slug, id, date, show],
  );
  const { run, ...said } = useChange(reload, async () => undefined);

  useEffect(() => {
    void load();
  }, [load]);

  if (found === null) return <Loading />;
  if (found === "gone") {
    return (
      <Part title={t("title")}>
        <Alert variant="warning">{t("gone")}</Alert>
      </Part>
    );
  }

  const { batch, students, closed } = found;
  const toggle = (student: number) => {
    const next = new Set(absent);
    if (next.has(student)) next.delete(student);
    else next.add(student);
    setAbsent(next);
  };

  async function save() {
    setPending(true);
    const answer = await run(() => saveDay(slug, id, date, [...absent]), t("saved", { absent: absent.size }));
    setPending(false);
    if (answer.data) show(answer.data);
  }

  return (
    <Part title={`${batch.name} · ${batch.course_name}`}>
      <p className="text-text">
        {batch.starts} – {batch.ends}
        {batch.room ? ` · ${batch.room}` : ""}
      </p>
      <div className="flex flex-wrap items-end gap-3">
        <Field id="attendance-day" label={t("day")}>
          {(control) => (
            <Input
              {...control}
              type="date"
              value={date}
              max={todayInIndia()}
              onChange={(event) => event.target.value && setDate(event.target.value)}
              controlSize="lg"
            />
          )}
        </Field>
      </div>
      <Said {...said} />
      {found.saved_at ? (
        <p className="text-sm text-muted">
          {t("savedBy", { name: found.saved_by ?? t("former"), at: day(found.saved_at, true) })}
        </p>
      ) : null}
      {closed ? <Alert variant="info">{t("closed")}</Alert> : null}
      {students.length === 0 ? (
        <p className="text-muted">{t("nobody")}</p>
      ) : (
        <>
          <p className="text-text">{t("howTo")}</p>
          <ul className="grid max-w-3xl gap-2 sm:grid-cols-2" data-testid="setu-marks" aria-label={t("list")}>
            {students.map((line) => {
              const away = absent.has(line.id);
              return (
                <li key={line.id}>
                  <Button
                    variant="outline"
                    size="lg"
                    aria-pressed={away}
                    disabled={closed}
                    onClick={() => toggle(line.id)}
                    className="w-full"
                  >
                    <span className="flex w-full items-center justify-between gap-3 text-start">
                      <span className="min-w-0 break-words">
                        {line.name}
                        <span className="block text-sm font-normal text-muted">{line.number}</span>
                      </span>
                      <span className={away ? "font-bold text-danger" : "text-success"}>
                        {away ? t("absent") : t("present")}
                      </span>
                    </span>
                  </Button>
                </li>
              );
            })}
          </ul>
          <div className="sticky bottom-0 flex flex-wrap items-center gap-4 border-t border-border bg-surface py-3">
            <p role="status" className="font-semibold text-text">
              {t("count", { absent: absent.size, total: students.length })}
            </p>
            {closed ? null : (
              <Button size="lg" loading={pending} onClick={() => void save()}>
                {t("save")}
              </Button>
            )}
          </div>
        </>
      )}
      <section aria-labelledby="attendance-month" className="space-y-3">
        <h3 id="attendance-month" className="text-lg font-semibold text-text">
          {t("sheet")}
        </h3>
        <div className="flex flex-wrap items-end gap-3">
          <Field id="attendance-month-pick" label={t("month")}>
            {(control) => (
              <Input
                {...control}
                type="month"
                value={month}
                onChange={(event) => event.target.value && setMonth(event.target.value)}
                controlSize="lg"
              />
            )}
          </Field>
          <a
            href={attendancePdfAddress(slug, id, month, locale === "hi" ? "hi" : "en")}
            className={buttonClasses({ variant: "outline", size: "lg" })}
          >
            {t("sheetPdf")}
          </a>
          {isHead ? (
            <a
              href={attendanceFileAddress(slug, id, month)}
              className={buttonClasses({ variant: "outline", size: "lg" })}
            >
              {t("sheetExcel")}
            </a>
          ) : null}
        </div>
      </section>
      <Link
        href={isDesk ? `/institute/work/${slug}/courses` : `/institute/work/${slug}/today`}
        prefetch={false}
        className={buttonClasses({ variant: "outline", size: "lg" })}
      >
        {isDesk ? t("backCourses") : t("backToday")}
      </Link>
    </Part>
  );
}
