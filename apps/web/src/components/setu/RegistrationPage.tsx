"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Field } from "@/components/ui/field";
import { Textarea } from "@/components/ui/input";
import { Link, useRouter } from "@/i18n/navigation";
import {
  acceptRegistration,
  declineRegistration,
  type FormPart,
  getForm,
  getRegistration,
  markContact,
  markWaiting,
  type Registration,
} from "@/lib/setu";
import { AnswerList } from "./AnswerFields";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, RegistrationBadge, Said, useChange, useDay } from "./parts";
import { SeatForm } from "./SeatForm";

type Found = { row: Registration; parts: FormPart[] };

/** `asked`: the form as it is now. `all`: also the fields that were hidden after somebody had filled them in. */
export async function getParts(slug: string): Promise<{ asked: FormPart[]; all: FormPart[] }> {
  const { data } = await getForm(slug);
  const asked = data?.parts ?? [];
  return { asked, all: [...(data?.everything ?? []), ...asked.filter((part) => part.key === "own")] };
}

/** `/institute/work/{slug}/registrations/{id}` (025 US2): read it, call, then accept, put on the waiting list or decline. */
export function RegistrationPage({ id }: { id: number }) {
  const t = useTranslations("setu");
  const day = useDay();
  const router = useRouter();
  const { institute, reload, mayDesk } = useInstitute();
  const { slug } = institute;
  const [found, setFound] = useState<Found | "gone" | null>(null);
  const [open, setOpen] = useState<"accept" | "decline" | null>(null);

  const load = useCallback(
    () =>
      Promise.all([getRegistration(slug, id), getParts(slug)]).then(([{ data }, parts]) =>
        setFound(data ? { row: data, parts: parts.all } : "gone"),
      ),
    [slug, id],
  );
  const { run, ...said } = useChange(reload, load);

  useEffect(() => {
    void load();
  }, [load]);

  const back = (
    <Link
      href={`/institute/work/${slug}/registrations`}
      prefetch={false}
      className={buttonClasses({ variant: "outline" })}
    >
      {t("registrations.back")}
    </Link>
  );
  if (found === null) return <Loading />;
  if (found === "gone") {
    return (
      <Part title={t("shell.nav.registrations")}>
        <Alert variant="warning">{t("errors.registration_gone")}</Alert>
        {back}
      </Part>
    );
  }

  const { row, parts } = found;
  const undecided = row.status !== "accepted" && row.status !== "declined";

  async function decline(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const reason = String(new FormData(event.currentTarget).get("reason") ?? "").trim();
    const answer = await run(
      () => (reason ? declineRegistration(slug, id, reason) : Promise.resolve({ status: 400, code: "reason_missing" })),
      t("registrations.declined"),
    );
    if (answer.status === 200) setOpen(null);
  }

  return (
    <Part title={row.name || t("shell.nav.registrations")}>
      <Said {...said} />
      <div className="space-y-1 text-text">
        <RegistrationBadge status={row.status} />
        <p>
          {row.course_name}
          {row.age === null ? null : ` · ${t("registrations.age", { age: row.age })}`}
        </p>
        <p className="text-sm text-muted">
          {t(row.for_self ? "registrations.bySelf" : "registrations.byParent", {
            name: row.sender ?? t("records.former"),
            date: day(row.sent, true),
          })}
        </p>
        {row.agreed_at ? (
          <p className="text-sm text-muted">
            {t("registrations.agreed", { name: row.agreed_name, date: day(row.agreed_at) })}
          </p>
        ) : null}
        {row.reason ? <p>{t("home.reason", { reason: row.reason })}</p> : null}
      </div>
      {row.same_child.length ? (
        <Alert variant="warning">{t("registrations.same", { numbers: row.same_child.join(", ") })}</Alert>
      ) : null}
      {row.student ? (
        <Link href={`/institute/work/${slug}/students/${row.student}`} prefetch={false} className={buttonClasses()}>
          {t("registrations.student")}
        </Link>
      ) : (
        <div className={cardClasses({ className: "p-5 sm:p-6" })}>
          <AnswerList parts={parts} answers={row.answers} />
        </div>
      )}
      {undecided && mayDesk ? (
        <section aria-label={t("registrations.decide")} className="space-y-4">
          <p className="max-w-prose text-muted">{t("registrations.callFirst")}</p>
          <div className="flex flex-wrap gap-3">
            <Button size="lg" aria-expanded={open === "accept"} onClick={() => setOpen("accept")}>
              {t("registrations.accept")}
            </Button>
            {row.status === "new" ? (
              <Button
                variant="outline"
                size="lg"
                onClick={() => void run(() => markContact(slug, id), t("registrations.contacted"))}
              >
                {t("registrations.contact")}
              </Button>
            ) : null}
            {row.status !== "waiting" ? (
              <Button
                variant="outline"
                size="lg"
                onClick={() => void run(() => markWaiting(slug, id), t("registrations.waitingNow"))}
              >
                {t("registrations.waiting")}
              </Button>
            ) : null}
            <Button variant="ghost" size="lg" aria-expanded={open === "decline"} onClick={() => setOpen("decline")}>
              {t("registrations.decline")}
            </Button>
          </div>
          {open === "accept" ? (
            <div className={cardClasses({ variant: "outlined", className: "p-5 sm:p-6" })}>
              <SeatForm
                slug={slug}
                before={{ course: row.course }}
                label={t("registrations.accept")}
                submit={t("registrations.acceptYes")}
                onSeat={async (seat) => {
                  const answer = await acceptRegistration(slug, id, seat);
                  if (answer.data) router.push(`/institute/work/${slug}/students/${answer.data.id}`);
                  return answer;
                }}
              >
                <Button variant="outline" onClick={() => setOpen(null)}>
                  {t("cancel")}
                </Button>
              </SeatForm>
            </div>
          ) : null}
          {open === "decline" ? (
            <form
              onSubmit={decline}
              noValidate
              aria-label={t("registrations.decline")}
              className={cardClasses({ variant: "outlined", className: "space-y-4 p-5 sm:p-6" })}
            >
              <Field id="decline-reason" label={t("registrations.reason")} help={t("registrations.reasonHint")}>
                {(control) => <Textarea {...control} name="reason" rows={2} maxLength={500} />}
              </Field>
              <div className="flex flex-wrap gap-3">
                <Button type="submit" variant="danger">
                  {t("registrations.declineYes")}
                </Button>
                <Button variant="outline" onClick={() => setOpen(null)}>
                  {t("cancel")}
                </Button>
              </div>
            </form>
          ) : null}
        </section>
      ) : null}
      {back}
    </Part>
  );
}
