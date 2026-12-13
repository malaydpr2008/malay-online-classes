"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useEffect, useState } from "react";
import { ErrorSummary } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { Link, useRouter } from "@/i18n/navigation";
import { addStudent, getForm, type InstituteForm } from "@/lib/setu";
import { AnswerFields, readAnswers } from "./AnswerFields";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, useFieldErrors, useProblem } from "./parts";
import { SeatFields, useLists, useSeat } from "./SeatForm";

type Lists = Exclude<ReturnType<typeof useLists>, "failed" | null>;

/** `/institute/work/{slug}/students/new` (025 US3): the same form, filled in at the counter with the family. */
export function StudentNew() {
  const t = useTranslations("setu");
  const { institute, mayDesk } = useInstitute();
  const lists = useLists(institute.slug);
  const [form, setForm] = useState<InstituteForm | "failed" | null>(null);

  useEffect(() => {
    void getForm(institute.slug).then(({ data }) => setForm(data ?? "failed"));
  }, [institute.slug]);

  return (
    <Part title={t("students.add")} intro={t("students.addIntro")}>
      {lists === null || form === null ? (
        <Loading />
      ) : lists === "failed" || form === "failed" || !mayDesk ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : lists.courses.length ? (
        <NewForm slug={institute.slug} lists={lists} form={form} />
      ) : (
        <>
          <Alert>{t("students.courseFirst")}</Alert>
          <Link href={`/institute/work/${institute.slug}/courses`} prefetch={false} className={buttonClasses()}>
            {t("courses.title")}
          </Link>
        </>
      )}
    </Part>
  );
}

function NewForm({ slug, lists, form }: { slug: string; lists: Lists; form: InstituteForm }) {
  const t = useTranslations("setu");
  const locale = useLocale();
  const router = useRouter();
  const problem = useProblem();
  const fieldErrors = useFieldErrors();
  const choice = useSeat(lists);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const typed = new FormData(event.currentTarget);
    if (!choice.seat.course) return setErrors({ course: t("errors.required") });
    setPending(true);
    const answer = await addStudent(slug, {
      ...choice.seat,
      answers: readAnswers(typed, form.parts),
      agreed: typed.get("agreed") === "on",
      language: locale === "hi" ? "hi" : "en",
    });
    if (answer.data) return router.push(`/institute/work/${slug}/students/${answer.data.id}`);
    setPending(false);
    setErrors(answer.fields ? fieldErrors(answer) : { form: problem(answer) });
  }

  return (
    <form onSubmit={onSubmit} noValidate className="max-w-xl space-y-8" aria-label={t("students.add")}>
      <ErrorSummary errors={[...new Set(Object.values(errors))]} />
      <div className="space-y-4">
        <SeatFields choice={choice} error={errors.course} />
      </div>
      <AnswerFields parts={form.parts} errors={errors} agreement={form.agreement} />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" size="lg" loading={pending}>
          {t("students.addYes")}
        </Button>
        <Link
          href={`/institute/work/${slug}/students`}
          prefetch={false}
          className={buttonClasses({ variant: "outline", size: "lg" })}
        >
          {t("cancel")}
        </Link>
      </div>
    </form>
  );
}
