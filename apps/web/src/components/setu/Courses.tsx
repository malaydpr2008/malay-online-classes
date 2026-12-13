"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import type { Schemas } from "@moc/api-client";
import { ErrorSummary, TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/choice";
import { Field } from "@/components/ui/field";
import { Input, Select, Textarea } from "@/components/ui/input";
import { Link } from "@/i18n/navigation";
import {
  addBatch,
  type Batch,
  changeBatch,
  classmatePhotoAddress,
  type Course,
  deleteBatch,
  deleteCourse,
  getBatches,
  getBatchStudents,
  getCourses,
  getPeople,
  type Language,
  makeCards,
  type Person,
  type Result,
  saveCourse,
} from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, Said, useChange, useDays, useProblem } from "./parts";
import { save } from "./StudentPapers";

const WEEK = [1, 2, 3, 4, 5, 6, 7];
type Found = { courses: Course[]; batches: Batch[]; people: Person[] };
type Run = <T>(change: () => Promise<Result<T>>, notice?: string) => Promise<Result<T>>;

/** `/institute/work/{slug}/courses` (025 US1): courses with their batches; a teacher reads only their own batches. */
export function Courses() {
  const t = useTranslations("setu");
  const { institute, reload, isDesk, mayDesk } = useInstitute();
  const { slug } = institute;
  const [found, setFound] = useState<Found | "failed" | null>(null);
  const [adding, setAdding] = useState(false);

  const load = useCallback(
    () =>
      Promise.all([getBatches(slug), isDesk ? getCourses(slug) : undefined, isDesk ? getPeople(slug) : undefined]).then(
        ([batches, courses, people]) =>
          setFound(
            batches.data && (!courses || courses.data)
              ? { batches: batches.data, courses: courses?.data ?? [], people: people?.data ?? [] }
              : "failed",
          ),
      ),
    [slug, isDesk],
  );
  const { run, ...said } = useChange(reload, load);

  useEffect(() => {
    void load();
  }, [load]);

  const title = t(isDesk ? "courses.title" : "shell.nav.batches");
  if (found === null || found === "failed") {
    return <Part title={title}>{found ? <Alert variant="warning">{t("loadFailed")}</Alert> : <Loading />}</Part>;
  }
  if (!isDesk) {
    return (
      <Part title={title}>
        {found.batches.length ? (
          <ul className="space-y-3" data-testid="setu-batches">
            {found.batches.map((batch) => (
              <BatchRow key={batch.id} batch={batch} withCourse slug={slug} />
            ))}
          </ul>
        ) : (
          <p className="text-text">{t("courses.noneOfYours")}</p>
        )}
      </Part>
    );
  }
  return (
    <Part title={title} intro={t("courses.intro")}>
      <Said {...said} />
      {found.courses.length ? (
        <ul className="space-y-5" data-testid="setu-courses">
          {found.courses.map((course) => (
            <CourseCard
              key={course.id}
              course={course}
              batches={found.batches.filter((batch) => batch.course === course.id)}
              people={found.people}
              slug={slug}
              run={run}
              mayDesk={mayDesk}
            />
          ))}
        </ul>
      ) : (
        <p className="text-text">{t("courses.none")}</p>
      )}
      {!mayDesk ? null : adding ? (
        <div className={cardClasses({ variant: "outlined", className: "p-5 sm:p-6" })}>
          <h3 className="mb-4 text-lg font-semibold text-text">{t("courses.add")}</h3>
          <CourseForm slug={slug} run={run} onClose={() => setAdding(false)} />
        </div>
      ) : (
        <Button size="lg" onClick={() => setAdding(true)}>
          {t("courses.add")}
        </Button>
      )}
    </Part>
  );
}

function CourseCard({
  course,
  batches,
  people,
  slug,
  run,
  mayDesk,
}: {
  course: Course;
  batches: Batch[];
  people: Person[];
  slug: string;
  run: Run;
  mayDesk: boolean;
}) {
  const t = useTranslations("setu");
  const [open, setOpen] = useState<"change" | "batch" | null>(null);
  const { name } = course;
  return (
    <li className={cardClasses({ className: "space-y-4 p-5" })}>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 space-y-1">
          <h3 className="text-lg font-semibold break-words text-text">
            {name} {course.in_form ? null : <Badge>{t("courses.hidden")}</Badge>}
          </h3>
          {course.subjects?.length ? <p className="text-sm text-muted">{course.subjects.join(", ")}</p> : null}
          {course.about ? <p className="text-text">{course.about}</p> : null}
        </div>
        {mayDesk ? (
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              aria-expanded={open === "change"}
              aria-label={t("courses.changeNamed", { name })}
              onClick={() => setOpen(open === "change" ? null : "change")}
            >
              {t("courses.change")}
            </Button>
            {batches.length ? null : (
              <Button
                variant="ghost"
                aria-label={t("courses.deleteNamed", { name })}
                onClick={() => void run(() => deleteCourse(slug, course.id), t("courses.deleted", { name }))}
              >
                {t("courses.delete")}
              </Button>
            )}
          </div>
        ) : null}
      </div>
      {open === "change" ? <CourseForm slug={slug} run={run} course={course} onClose={() => setOpen(null)} /> : null}
      {batches.length ? (
        <ul className="space-y-3">
          {batches.map((batch) => (
            <BatchRow key={batch.id} batch={batch} slug={slug} people={people} run={mayDesk ? run : undefined} />
          ))}
        </ul>
      ) : null}
      {!mayDesk ? null : open === "batch" ? (
        <div className="border-t border-border pt-4">
          <h4 className="mb-4 font-semibold text-text">{t("batch.addTo", { course: name })}</h4>
          <BatchForm slug={slug} run={run} course={course.id} people={people} onClose={() => setOpen(null)} />
        </div>
      ) : (
        <Button variant="outline" aria-label={t("batch.addTo", { course: name })} onClick={() => setOpen("batch")}>
          {t("batch.add")}
        </Button>
      )}
    </li>
  );
}

function CourseForm({ slug, run, course, onClose }: { slug: string; run: Run; course?: Course; onClose: () => void }) {
  const t = useTranslations("setu");
  const problem = useProblem();
  const [errors, setErrors] = useState<{ name?: string; form?: string }>({});
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: string) => String(form.get(name) ?? "").trim();
    if (!text("name")) return setErrors({ name: t("errors.required") });
    const subjects = text("subjects")
      .split(/[,\n]/)
      .map((subject) => subject.trim())
      .filter(Boolean);
    const body = { name: text("name"), about: text("about"), subjects, in_form: form.get("in_form") === "on" };
    setPending(true);
    const answer = await run(() => saveCourse(slug, body, course?.id), t("saved"));
    setPending(false);
    if (answer.data) return onClose();
    setErrors(answer.code === "name_taken" ? { name: problem(answer) } : { form: problem(answer) });
  }

  return (
    <form
      onSubmit={onSubmit}
      noValidate
      className="max-w-xl space-y-4"
      aria-label={course ? t("courses.changeNamed", { name: course.name }) : t("courses.add")}
    >
      <ErrorSummary errors={errors.form ? [errors.form] : []} />
      <TextField
        label={t("courses.name")}
        hint={t("courses.nameHint")}
        name="name"
        maxLength={120}
        defaultValue={course?.name}
        error={errors.name}
      />
      <TextField
        label={t("courses.subjects")}
        hint={t("courses.subjectsHint")}
        name="subjects"
        maxLength={600}
        defaultValue={course?.subjects?.join(", ")}
      />
      <Field id={`about-${course?.id ?? "new"}`} label={t("courses.about")} marker={t("form.optional")}>
        {(control) => <Textarea {...control} name="about" rows={2} maxLength={500} defaultValue={course?.about} />}
      </Field>
      <Checkbox
        name="in_form"
        label={t("courses.inForm")}
        hint={t("courses.inFormHint")}
        defaultChecked={course?.in_form ?? true}
      />
      <Buttons pending={pending} onClose={onClose} />
    </form>
  );
}

function Buttons({ pending, onClose }: { pending: boolean; onClose: () => void }) {
  const t = useTranslations("setu");
  return (
    <div className="flex flex-wrap gap-3">
      <Button type="submit" loading={pending}>
        {t("details.save")}
      </Button>
      <Button variant="outline" disabled={pending} onClick={onClose}>
        {t("cancel")}
      </Button>
    </div>
  );
}

type Opened = "change" | "students" | "cards";

/** A new identity card for every student of the batch, 10 to an A4 sheet (026 US4, research R7). */
function BatchCards({ slug, batch }: { slug: string; batch: Batch }) {
  const t = useTranslations("setu.batch");
  const locale = useLocale();
  const { reload } = useInstitute();
  const { run, ...said } = useChange(reload, async () => undefined);
  const [language, setLanguage] = useState<Language>(locale === "hi" ? "hi" : "en");
  const [until, setUntil] = useState("");
  const [pending, setPending] = useState(false);

  async function make(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    const { data } = await run(() => makeCards(slug, batch.id, language, until), t("cardsMade"));
    setPending(false);
    if (data) save(data, `cards-${batch.name}.pdf`);
  }

  return (
    <form onSubmit={(event) => void make(event)} className="max-w-xl space-y-4" aria-label={t("cards")}>
      <p className="text-text">{t("cardsIntro")}</p>
      <div className="flex flex-wrap items-end gap-3">
        <Field id={`cards-until-${batch.id}`} label={t("validUntil")} help={t("validUntilHint")}>
          {(control) => (
            <Input {...control} type="date" value={until} onChange={(event) => setUntil(event.target.value)} />
          )}
        </Field>
        <Field id={`cards-language-${batch.id}`} label={t("language")}>
          {(control) => (
            <Select {...control} value={language} onChange={(event) => setLanguage(event.target.value as Language)}>
              <option value="en">English</option>
              <option value="hi">हिन्दी</option>
            </Select>
          )}
        </Field>
      </div>
      <Said {...said} />
      <Button type="submit" size="lg" loading={pending}>
        {t("cardsMake")}
      </Button>
    </form>
  );
}

function BatchRow({
  batch,
  slug,
  people,
  run,
  withCourse = false,
}: {
  batch: Batch;
  slug: string;
  people?: Person[];
  run?: Run;
  withCourse?: boolean;
}) {
  const t = useTranslations("setu.batch");
  const days = useDays();
  const [open, setOpen] = useState<Opened | null>(null);
  const { name } = batch;
  const toggle = (part: Opened) => setOpen(open === part ? null : part);
  return (
    <li className="space-y-4 rounded-lg bg-surface-2 p-4" data-testid="setu-batch">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 space-y-1 text-text">
          <p className="font-semibold break-words">
            {name} {batch.closed ? <Badge variant="outline">{t("closed")}</Badge> : null}
            {!batch.closed && batch.taken >= batch.seats ? <Badge variant="warning">{t("full")}</Badge> : null}
          </p>
          {withCourse ? <p>{batch.course_name}</p> : null}
          <p>
            {days(batch.days)} · {batch.starts} – {batch.ends}
          </p>
          <p className="text-sm">
            {[batch.room, batch.teacher?.name, t("seatsTaken", { taken: batch.taken, seats: batch.seats })]
              .filter(Boolean)
              .join(" · ")}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {batch.taken ? (
            <Link
              href={`/institute/work/${slug}/batches/${batch.id}`}
              prefetch={false}
              aria-label={t("attendanceNamed", { name })}
              className={buttonClasses({ variant: "outline" })}
            >
              {t("attendance")}
            </Link>
          ) : null}
          {batch.taken && run ? (
            <Button
              variant="outline"
              aria-expanded={open === "cards"}
              aria-label={t("cardsNamed", { name })}
              onClick={() => toggle("cards")}
            >
              {t("cards")}
            </Button>
          ) : null}
          {batch.taken ? (
            <Button
              variant="outline"
              aria-expanded={open === "students"}
              aria-label={t("studentsNamed", { name })}
              onClick={() => toggle("students")}
            >
              {t("students")}
            </Button>
          ) : null}
          {run ? (
            <>
              <Button
                variant="outline"
                aria-expanded={open === "change"}
                aria-label={t("changeNamed", { name })}
                onClick={() => toggle("change")}
              >
                {t("change")}
              </Button>
              <Button
                variant="ghost"
                aria-label={t(batch.closed ? "openNamed" : "closeNamed", { name })}
                onClick={() =>
                  void run(
                    () => changeBatch(slug, batch.id, { closed: !batch.closed }),
                    t(batch.closed ? "opened" : "closedNow", { name }),
                  )
                }
              >
                {t(batch.closed ? "open" : "close")}
              </Button>
              {batch.taken ? null : (
                <Button
                  variant="ghost"
                  aria-label={t("deleteNamed", { name })}
                  onClick={() => void run(() => deleteBatch(slug, batch.id), t("deleted", { name }))}
                >
                  {t("delete")}
                </Button>
              )}
            </>
          ) : null}
        </div>
      </div>
      {open === "students" ? <Classmates slug={slug} batch={batch.id} /> : null}
      {open === "cards" ? <BatchCards slug={slug} batch={batch} /> : null}
      {open === "change" && run ? (
        <BatchForm
          slug={slug}
          run={run}
          course={batch.course}
          batch={batch}
          people={people ?? []}
          onClose={() => setOpen(null)}
        />
      ) : null}
    </li>
  );
}

/** Names, numbers and photos only: what a teacher may see (research R13). */
function Classmates({ slug, batch }: { slug: string; batch: number }) {
  const t = useTranslations("setu");
  const [rows, setRows] = useState<Schemas["Classmate"][] | "failed" | null>(null);

  useEffect(() => {
    void getBatchStudents(slug, batch).then(({ data }) => setRows(data ?? "failed"));
  }, [slug, batch]);

  if (rows === null) return <Loading />;
  if (rows === "failed") return <Alert variant="warning">{t("loadFailed")}</Alert>;
  return (
    <ol className="grid gap-x-6 gap-y-1 border-t border-border pt-4 text-text sm:grid-cols-2">
      {rows.map((row) => (
        <li key={row.number} className="flex min-w-0 items-center gap-3">
          {row.photo ? (
            // eslint-disable-next-line @next/next/no-img-element -- a private file of this institute; the name is beside it
            <img
              src={classmatePhotoAddress(slug, batch, row.photo)}
              alt=""
              width={40}
              height={48}
              loading="lazy"
              className="h-12 w-10 shrink-0 rounded-md object-cover"
            />
          ) : null}
          <span className="min-w-0 break-words">
            {row.name} <span className="text-sm text-muted">{row.number}</span>
          </span>
        </li>
      ))}
    </ol>
  );
}

function BatchForm({
  slug,
  run,
  course,
  batch,
  people,
  onClose,
}: {
  slug: string;
  run: Run;
  course: number;
  batch?: Batch;
  people: Person[];
  onClose: () => void;
}) {
  const t = useTranslations("setu");
  const days = useDays();
  const problem = useProblem();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: string) => String(form.get(name) ?? "").trim();
    const chosen = form.getAll("days").map(Number);
    const missing: Record<string, string> = {};
    for (const name of ["name", "starts", "ends", "seats"]) if (!text(name)) missing[name] = t("errors.required");
    if (!chosen.length) missing.days = t("batch.daysMissing");
    setErrors(missing);
    if (Object.keys(missing).length) return;
    const body = {
      course,
      name: text("name"),
      days: chosen,
      starts: text("starts").slice(0, 5),
      ends: text("ends").slice(0, 5),
      room: text("room"),
      teacher: Number(text("teacher")) || null,
      seats: Number(text("seats")),
    };
    setPending(true);
    const answer = await run(() => (batch ? changeBatch(slug, batch.id, body) : addBatch(slug, body)), t("saved"));
    setPending(false);
    if (answer.data) return onClose();
    if (answer.code === "name_taken") setErrors({ name: problem(answer) });
    else if (answer.code === "times") setErrors({ ends: problem(answer) });
    else if (answer.fields?.seats) setErrors({ seats: t("batch.seatsWrong") });
    else setErrors({ form: problem(answer) });
  }

  return (
    <form
      onSubmit={onSubmit}
      noValidate
      className="max-w-xl space-y-4"
      aria-label={batch ? t("batch.changeNamed", { name: batch.name }) : t("batch.add")}
    >
      <ErrorSummary errors={errors.form ? [errors.form] : []} />
      <TextField
        label={t("batch.name")}
        hint={t("batch.nameHint")}
        name="name"
        maxLength={60}
        defaultValue={batch?.name}
        error={errors.name}
      />
      <fieldset>
        <legend className="text-sm font-semibold text-text">{t("batch.days")}</legend>
        <div className="flex flex-wrap gap-x-5">
          {WEEK.map((day) => (
            <Checkbox
              key={day}
              name="days"
              value={day}
              label={days([day])}
              defaultChecked={batch ? batch.days.includes(day) : day < 7}
            />
          ))}
        </div>
        {errors.days ? <p className="text-sm font-medium text-danger">{errors.days}</p> : null}
      </fieldset>
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField
          label={t("batch.starts")}
          name="starts"
          type="time"
          defaultValue={batch?.starts}
          error={errors.starts}
        />
        <TextField label={t("batch.ends")} name="ends" type="time" defaultValue={batch?.ends} error={errors.ends} />
        <TextField label={t("batch.room")} name="room" maxLength={60} defaultValue={batch?.room} />
        <TextField
          label={t("batch.seats")}
          name="seats"
          type="number"
          inputMode="numeric"
          min={1}
          max={500}
          defaultValue={batch?.seats ?? 30}
          error={errors.seats}
        />
      </div>
      <Field id={`teacher-${batch?.id ?? `new-${course}`}`} label={t("batch.teacher")}>
        {(control) => (
          <Select {...control} name="teacher" defaultValue={batch?.teacher?.id ?? ""} controlSize="lg">
            <option value="">{t("batch.noTeacher")}</option>
            {people.map((person) => (
              <option key={person.id} value={person.id}>
                {person.name}
              </option>
            ))}
          </Select>
        )}
      </Field>
      <Buttons pending={pending} onClose={onClose} />
    </form>
  );
}
