"use client";

import { useTranslations } from "next-intl";
import { useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import {
  getMyRegistrations,
  getMyStudents,
  type MyRegistration,
  type MyStudent,
  takeBackRegistration,
} from "@/lib/setu";
import { RegistrationBadge, Said, useDay, useDays, useProblem } from "./parts";

type Found = { students: MyStudent[]; registrations: MyRegistration[] };

/** On `/setu`: oneself and one's children, and what was sent and isn't decided (025 US2, FR-009). */
export function MyStudents({ onFound }: { onFound: (some: boolean) => void }) {
  const t = useTranslations("setu");
  const problem = useProblem();
  const [found, setFound] = useState<Found | "failed" | null>(null);
  const [said, setSaid] = useState<{ notice?: string; error?: string }>({});

  const load = useCallback(
    () =>
      Promise.all([getMyStudents(), getMyRegistrations()]).then(([students, registrations]) => {
        if (!students.data || !registrations.data) return setFound("failed");
        setFound({ students: students.data, registrations: registrations.data });
        onFound(Boolean(students.data.length || registrations.data.length));
      }),
    [onFound],
  );

  useEffect(() => {
    void load();
  }, [load]);

  async function takeBack(row: MyRegistration) {
    const answer = await takeBackRegistration(row.id);
    const worked = answer.status === 204;
    setSaid(worked ? { notice: t("mine.takenBack") } : { error: problem(answer) });
    await load();
  }

  if (found === null) return null; // the page around it already says that it loads
  if (found === "failed") return <Alert variant="warning">{t("loadFailed")}</Alert>;
  if (!found.students.length && !found.registrations.length) return <Said {...said} />;
  return (
    <>
      <Said {...said} />
      {found.students.length ? (
        <section aria-labelledby="my-students" className="space-y-4">
          <h3 id="my-students" className="text-lg font-semibold text-text">
            {t("mine.students")}
          </h3>
          <ul className="grid gap-4 sm:grid-cols-2" data-testid="setu-my-students">
            {found.students.map((student) => (
              <StudentCard key={`${student.institute} ${student.number}`} student={student} />
            ))}
          </ul>
        </section>
      ) : null}
      {found.registrations.length ? (
        <section aria-labelledby="my-registrations" className="space-y-4">
          <h3 id="my-registrations" className="text-lg font-semibold text-text">
            {t("mine.registrations")}
          </h3>
          <ul className="space-y-3" data-testid="setu-my-registrations">
            {found.registrations.map((row) => (
              <RegistrationCard key={row.id} row={row} onTakeBack={() => takeBack(row)} />
            ))}
          </ul>
        </section>
      ) : null}
    </>
  );
}

function StudentCard({ student }: { student: MyStudent }) {
  const t = useTranslations("setu.mine");
  const days = useDays();
  const { batch } = student;
  return (
    <li className={cardClasses({ className: "space-y-2 p-5" })}>
      <p className="text-lg font-semibold break-words text-text">{student.name}</p>
      <p className="text-sm text-muted">
        {student.institute} · {t("number", { number: student.number })}
      </p>
      <p className="font-medium text-text">{student.course_name}</p>
      {student.status === "left" ? (
        <Badge>{t("left")}</Badge>
      ) : batch ? (
        <div className="text-text">
          <p>{batch.name}</p>
          <p>{days(batch.days)}</p>
          <p>
            {batch.starts} – {batch.ends}
            {batch.room ? ` · ${batch.room}` : null}
          </p>
        </div>
      ) : (
        <p className="text-text">{t("noBatch")}</p>
      )}
      <p className="text-sm text-text">
        {t("phone")}{" "}
        <a href={`tel:${student.phone}`} className="inline-flex min-h-11 items-center font-semibold underline">
          {student.phone}
        </a>
      </p>
    </li>
  );
}

function RegistrationCard({ row, onTakeBack }: { row: MyRegistration; onTakeBack: () => Promise<void> }) {
  const t = useTranslations("setu.mine");
  const common = useTranslations("setu");
  const day = useDay();
  const [sure, setSure] = useState(false);
  const [pending, setPending] = useState(false);
  const waits = row.status !== "declined" && !row.paused;

  return (
    <li className={cardClasses({ className: "space-y-4 p-5" })}>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 space-y-1">
          <p className="font-semibold break-words text-text">{row.name}</p>
          <p className="text-sm text-muted">
            {row.institute} · {row.course_name} · {day(row.sent)}
          </p>
          <RegistrationBadge status={row.status} />
          {row.reason ? <p className="text-sm text-text">{common("home.reason", { reason: row.reason })}</p> : null}
          {row.paused ? <p className="text-sm text-text">{t("paused")}</p> : null}
        </div>
        {waits ? (
          <div className="flex flex-wrap gap-2">
            <Link
              href={`/setu/my/${row.id}`}
              prefetch={false}
              className={buttonClasses({ variant: "outline" })}
              aria-label={t("correctNamed", { name: row.name })}
            >
              {t("correct")}
            </Link>
            <Button
              variant="ghost"
              aria-expanded={sure}
              aria-label={t("takeBackNamed", { name: row.name })}
              onClick={() => setSure(!sure)}
            >
              {t("takeBack")}
            </Button>
          </div>
        ) : null}
      </div>
      {sure && waits ? (
        <div className="space-y-3 border-t border-border pt-4">
          <p className="text-text">{t("takeBackSure", { institute: row.institute })}</p>
          <div className="flex flex-wrap gap-3">
            <Button
              variant="danger"
              loading={pending}
              onClick={() => {
                setPending(true);
                void onTakeBack().then(() => setPending(false));
              }}
            >
              {t("takeBackYes")}
            </Button>
            <Button variant="outline" disabled={pending} onClick={() => setSure(false)}>
              {common("cancel")}
            </Button>
          </div>
        </div>
      ) : null}
    </li>
  );
}
