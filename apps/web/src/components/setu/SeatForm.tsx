"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, type ReactNode, useEffect, useState } from "react";
import { ErrorSummary } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/choice";
import { Field } from "@/components/ui/field";
import { Select } from "@/components/ui/input";
import { type Batch, type Course, getBatches, getCourses, type Result, type Seat } from "@/lib/setu";
import { Loading, useDays, useProblem } from "./parts";

type Lists = { courses: Course[]; batches: Batch[] };

/** Course and batch lists of the institute; null while they load. */
export function useLists(slug: string): Lists | "failed" | null {
  const [lists, setLists] = useState<Lists | "failed" | null>(null);
  useEffect(() => {
    void Promise.all([getCourses(slug), getBatches(slug)]).then(([courses, batches]) =>
      setLists(courses.data && batches.data ? { courses: courses.data, batches: batches.data } : "failed"),
    );
  }, [slug]);
  return lists;
}

/** Into which course and batch: when accepting, adding and moving. A full batch is chosen on purpose (025 spec). */
export function useSeat(lists: Lists, before: { course?: number; batch?: number | null } = {}) {
  const first = lists.courses.length === 1 ? lists.courses[0]!.id : 0;
  const [course, setCourse] = useState(before.course ?? first);
  const [batch, setBatch] = useState(before.batch ?? 0);
  const [fullOk, setFullOk] = useState(false);
  const open = lists.batches.filter((one) => one.course === course && (!one.closed || one.id === before.batch));
  const chosen = open.find((one) => one.id === batch);
  const isFull = Boolean(chosen && chosen.id !== before.batch && chosen.taken >= chosen.seats);
  const seat: Seat = { course, batch: chosen?.id ?? null, full_ok: isFull && fullOk };
  return { seat, open, isFull, fullOk, setFullOk, setBatch, setCourse, courses: lists.courses };
}

export function SeatFields({ choice, error }: { choice: ReturnType<typeof useSeat>; error?: string }) {
  const t = useTranslations("setu");
  const days = useDays();
  return (
    <>
      <Field id="seat-course" label={t("form.course")} error={error}>
        {(control) => (
          <Select
            {...control}
            value={choice.seat.course || ""}
            onChange={(event) => {
              choice.setCourse(Number(event.target.value));
              choice.setBatch(0);
            }}
            controlSize="lg"
          >
            <option value="">{t("form.choose")}</option>
            {choice.courses.map((course) => (
              <option key={course.id} value={course.id}>
                {course.name}
              </option>
            ))}
          </Select>
        )}
      </Field>
      <Field id="seat-batch" label={t("seat.batch")}>
        {(control) => (
          <Select
            {...control}
            value={choice.seat.batch ?? ""}
            onChange={(event) => choice.setBatch(Number(event.target.value))}
            controlSize="lg"
          >
            <option value="">{t("seat.later")}</option>
            {choice.open.map((batch) => (
              <option key={batch.id} value={batch.id}>
                {t("seat.option", {
                  name: batch.name,
                  days: days(batch.days),
                  starts: batch.starts,
                  free: Math.max(0, batch.seats - batch.taken),
                })}
              </option>
            ))}
          </Select>
        )}
      </Field>
      {choice.isFull ? (
        <Checkbox
          label={t("seat.fullOk")}
          checked={choice.fullOk}
          onChange={(event) => choice.setFullOk(event.target.checked)}
        />
      ) : null}
    </>
  );
}

/** The two fields with their own button: accepting a registration, and moving a student. */
export function SeatForm({
  slug,
  before,
  label,
  submit,
  onSeat,
  children,
}: {
  slug: string;
  before: { course: number; batch?: number | null };
  label: string;
  submit: string;
  onSeat: (seat: Seat) => Promise<Result<unknown>>;
  children?: ReactNode;
}) {
  const t = useTranslations("setu");
  const lists = useLists(slug);
  if (lists === null) return <Loading />;
  if (lists === "failed") return <Alert variant="warning">{t("loadFailed")}</Alert>;
  return (
    <Filled lists={lists} before={before} label={label} submit={submit} onSeat={onSeat}>
      {children}
    </Filled>
  );
}

function Filled({
  lists,
  before,
  label,
  submit,
  onSeat,
  children,
}: {
  lists: Lists;
  before: { course: number; batch?: number | null };
  label: string;
  submit: string;
  onSeat: (seat: Seat) => Promise<Result<unknown>>;
  children?: ReactNode;
}) {
  const t = useTranslations("setu");
  const problem = useProblem();
  const choice = useSeat(lists, before);
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!choice.seat.course) return setError(t("errors.required"));
    setPending(true);
    const answer = await onSeat(choice.seat);
    if (answer.data) return; // the page around it goes on
    setPending(false);
    setError(problem(answer));
  }

  return (
    <form onSubmit={onSubmit} noValidate className="max-w-xl space-y-4" aria-label={label}>
      <ErrorSummary errors={error ? [error] : []} />
      <SeatFields choice={choice} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" loading={pending}>
          {submit}
        </Button>
        {children}
      </div>
    </form>
  );
}
