"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, type ReactNode, useCallback, useEffect, useState } from "react";
import { ErrorSummary, TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link, useRouter } from "@/i18n/navigation";
import {
  changeStudent,
  deleteStudent,
  disconnectAccount,
  type FormPart,
  getStudent,
  getStudentLog,
  type Result,
  type Student,
  type StudentLine,
} from "@/lib/setu";
import { AnswerFields, AnswerList, readAnswers, useWords } from "./AnswerFields";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, Said, useChange, useDay, useFieldErrors, useProblem } from "./parts";
import { getParts } from "./RegistrationPage";
import { SeatForm } from "./SeatForm";
import { StudentDocuments } from "./Documents";
import { StudentPapers, StudentPrint } from "./StudentPapers";

type Found = { student: Student; parts: FormPart[]; asked: FormPart[] };
type Open = "change" | "seat" | "left" | "delete" | null;

/** `/institute/work/{slug}/students/{id}` (025 US3, US4): one student's record for the office. */
export function StudentPage({ id }: { id: number }) {
  const t = useTranslations("setu");
  const day = useDay();
  const router = useRouter();
  const { institute, reload, isHead, mayDesk, mayChange } = useInstitute();
  const { slug } = institute;
  const [found, setFound] = useState<Found | "gone" | null>(null);
  const [open, setOpen] = useState<Open>(null);

  const load = useCallback(
    () =>
      Promise.all([getStudent(slug, id), getParts(slug)]).then(([{ data }, parts]) =>
        setFound(data ? { student: data, parts: parts.all, asked: parts.asked } : "gone"),
      ),
    [slug, id],
  );
  const { run, ...said } = useChange(reload, load);

  useEffect(() => {
    void load();
  }, [load]);

  const back = (
    <Link href={`/institute/work/${slug}/students`} prefetch={false} className={buttonClasses({ variant: "outline" })}>
      {t("students.back")}
    </Link>
  );
  if (found === null) return <Loading />;
  if (found === "gone") {
    return (
      <Part title={t("shell.nav.students")}>
        <Alert variant="warning">{t("errors.student_gone")}</Alert>
        {back}
      </Part>
    );
  }

  const { student, parts, asked } = found;
  const left = student.status === "left";

  async function saved(change: () => Promise<Result<Student>>): Promise<Result<Student>> {
    const answer = await run(change, t("saved"));
    if (answer.data) setOpen(null);
    return answer;
  }

  async function remove(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const reason = String(new FormData(event.currentTarget).get("reason") ?? "").trim();
    const answer = await run(() => deleteStudent(slug, id, reason));
    if (answer.status === 204) router.push(`/institute/work/${slug}/students`);
  }

  const button = (part: Exclude<Open, null>, label: string, variant: "outline" | "ghost" = "outline") => (
    <Button variant={variant} aria-expanded={open === part} onClick={() => setOpen(open === part ? null : part)}>
      {label}
    </Button>
  );
  const cancel = (
    <Button variant="outline" onClick={() => setOpen(null)}>
      {t("cancel")}
    </Button>
  );
  const box = cardClasses({ variant: "outlined", className: "space-y-4 p-5 sm:p-6" });
  return (
    <Part title={student.name}>
      <Said {...said} />
      <dl className="grid gap-4 text-text sm:grid-cols-3" data-testid="setu-student">
        <div>
          <dt className="text-sm text-muted">{t("students.number")}</dt>
          <dd className="font-semibold">
            {student.number} {left ? <Badge>{t("students.left")}</Badge> : null}
          </dd>
        </div>
        <div>
          <dt className="text-sm text-muted">{t("students.courseBatch")}</dt>
          <dd className="font-semibold break-words">
            {student.course_name} · {student.batch_name ?? t("seat.later")}
          </dd>
        </div>
        <div>
          <dt className="text-sm text-muted">{t("students.since")}</dt>
          <dd>{day(student.since)}</dd>
        </div>
      </dl>
      {mayDesk ? (
        <div className="flex flex-wrap gap-2">
          {button("change", t("students.change"))}
          {left ? null : button("seat", t("students.move"))}
          {left ? (
            <Button variant="outline" onClick={() => void saved(() => changeStudent(slug, id, { left: false }))}>
              {t("students.comeBack")}
            </Button>
          ) : (
            button("left", t("students.hasLeft"), "ghost")
          )}
          {mayChange ? button("delete", t("students.delete"), "ghost") : null}
        </div>
      ) : null}
      {open === "seat" ? (
        <div className={box}>
          <SeatForm
            slug={slug}
            before={student}
            label={t("students.move")}
            submit={t("details.save")}
            onSeat={(seat) => saved(() => changeStudent(slug, id, { seat }))}
          >
            {cancel}
          </SeatForm>
        </div>
      ) : null}
      {open === "left" ? (
        <div className={box}>
          <p className="text-text">{t("students.leftSure", { name: student.name })}</p>
          <div className="flex flex-wrap gap-3">
            <Button variant="danger" onClick={() => void saved(() => changeStudent(slug, id, { left: true }))}>
              {t("students.leftYes")}
            </Button>
            {cancel}
          </div>
        </div>
      ) : null}
      {open === "delete" ? (
        <form onSubmit={remove} noValidate className={box} aria-label={t("students.delete")}>
          <p className="text-text">{t("students.deleteSure")}</p>
          <TextField label={t("students.deleteReason")} name="reason" maxLength={500} />
          <div className="flex flex-wrap gap-3">
            <Button type="submit" variant="danger">
              {t("students.deleteYes")}
            </Button>
            {cancel}
          </div>
        </form>
      ) : null}
      {open === "change" ? (
        <ChangeForm
          student={student}
          parts={asked}
          onSave={(answers) => saved(() => changeStudent(slug, id, { answers }))}
        >
          {cancel}
        </ChangeForm>
      ) : (
        <div className={cardClasses({ className: "space-y-4 p-5 sm:p-6" })}>
          <AnswerList parts={parts} answers={student.answers} />
          {student.agreed_at ? (
            <p className="text-sm text-muted">
              {t("registrations.agreed", { name: student.agreed_name, date: day(student.agreed_at) })}
            </p>
          ) : null}
        </div>
      )}
      <section aria-labelledby="accounts" className="space-y-3">
        <h3 id="accounts" className="text-lg font-semibold text-text">
          {t("students.accounts")}
        </h3>
        {student.accounts.length ? (
          <ul className="space-y-3" data-testid="setu-accounts">
            {student.accounts.map((account) => (
              <li
                key={account.id}
                className={cardClasses({ className: "flex flex-wrap items-center justify-between gap-4 p-4" })}
              >
                <p className="min-w-0 break-words text-text">
                  <span className="font-semibold">{account.name}</span>{" "}
                  <Badge>{t(`students.relations.${account.relation}`)}</Badge>
                  <span className="block text-sm break-all text-muted">{account.email}</span>
                </p>
                {mayDesk ? (
                  <Button
                    variant="ghost"
                    aria-label={t("students.disconnectNamed", { name: account.name })}
                    onClick={() =>
                      void run(
                        () => disconnectAccount(slug, id, account.id),
                        t("students.disconnected", { name: account.name }),
                      )
                    }
                  >
                    {t("people.remove")}
                  </Button>
                ) : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="max-w-prose text-text">{t("students.noAccounts")}</p>
        )}
      </section>
      <StudentPrint slug={slug} student={student} mayDesk={mayDesk} run={run} />
      <StudentPapers slug={slug} student={student} mayDesk={mayDesk} run={run} />
      <StudentDocuments slug={slug} student={student.id} mayDesk={mayDesk} />
      {isHead ? <History slug={slug} id={id} parts={parts} since={student} /> : null}
      {back}
    </Part>
  );
}

function ChangeForm({
  student,
  parts,
  onSave,
  children,
}: {
  student: Student;
  parts: FormPart[];
  onSave: (answers: Record<string, unknown>) => Promise<Result<Student>>;
  children: ReactNode;
}) {
  const t = useTranslations("setu");
  const problem = useProblem();
  const fieldErrors = useFieldErrors();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const typed = readAnswers(new FormData(event.currentTarget), parts);
    setPending(true);
    const answer = await onSave(typed);
    if (answer.data) return; // the form is closed
    setPending(false);
    setErrors(answer.fields ? fieldErrors(answer) : { form: problem(answer) });
  }

  return (
    <form onSubmit={onSubmit} noValidate className="max-w-xl space-y-8" aria-label={t("students.change")}>
      <ErrorSummary errors={[...new Set(Object.values(errors))]} />
      <AnswerFields parts={parts} values={student.answers} errors={errors} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" loading={pending}>
          {t("details.save")}
        </Button>
        {children}
      </div>
    </form>
  );
}

/** For the heads: who looked and who changed what; never the values. Opens on demand, again after each change. */
function History({ slug, id, parts, since }: { slug: string; id: number; parts: FormPart[]; since: Student }) {
  const t = useTranslations("setu.students");
  const common = useTranslations("setu");
  const words = useWords();
  const day = useDay();
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState<StudentLine[] | "failed" | null>(null);

  useEffect(() => {
    if (open) void getStudentLog(slug, id).then(({ data }) => setRows(data ?? "failed"));
  }, [slug, id, open, since]);

  const labels = new Map(parts.flatMap((part) => part.items).map((item) => [item.key, words(item.label)]));
  const text = (value: unknown) => (typeof value === "string" ? value : "");

  return (
    <section aria-labelledby="history" className="space-y-3">
      <h3 id="history" className="text-lg font-semibold text-text">
        {t("history")}
      </h3>
      <p className="max-w-prose text-muted">{common("records.intro")}</p>
      <Button variant="outline" aria-expanded={open} onClick={() => setOpen(!open)}>
        {t(open ? "historyHide" : "historyShow")}
      </Button>
      {!open ? null : rows === null ? (
        <Loading />
      ) : rows === "failed" ? (
        <Alert variant="warning">{common("loadFailed")}</Alert>
      ) : (
        <ol className="max-w-3xl divide-y divide-border" data-testid="setu-history">
          {rows.map((row, index) => (
            <li key={`${row.at}-${index}`} className="py-3">
              <p className="break-words text-text">
                {t(`log.${row.action}`, {
                  fields: Array.isArray(row.detail.fields)
                    ? row.detail.fields.map((field) => labels.get(String(field)) ?? String(field)).join(", ")
                    : "",
                  course: text(row.detail.course),
                  batch: text(row.detail.batch) || common("seat.later"),
                  kind: text(row.detail.kind),
                  number: text(row.detail.number),
                })}
              </p>
              <p className="text-sm text-muted">
                {day(row.at, true)} · {common("records.by", { name: row.by ?? common("records.former") })}
              </p>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
