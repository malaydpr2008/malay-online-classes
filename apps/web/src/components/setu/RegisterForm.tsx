"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, type ReactNode, useState } from "react";
import { ErrorSummary } from "@/components/auth/fields";
import { Button } from "@/components/ui/button";
import { Radio } from "@/components/ui/choice";
import type { Schemas } from "@moc/api-client";
import type { OpenInstitute, Result } from "@/lib/setu";
import { AnswerFields, CourseField, readAnswers } from "./AnswerFields";
import { useFieldErrors, useProblem } from "./parts";

type Filled = Schemas["SendRequest"];

/** The form somebody fills in for themselves or their child (025 US2); the same one corrects what was sent. */
export function RegisterForm({
  institute,
  before,
  submit,
  send,
  onDone,
  children,
}: {
  institute: OpenInstitute;
  before?: Schemas["MyRegistrationForm"];
  submit: string;
  send: (body: Filled) => Promise<Result<unknown>>;
  onDone: () => void;
  children?: ReactNode;
}) {
  const t = useTranslations("setu");
  const locale = useLocale();
  const problem = useProblem();
  const fieldErrors = useFieldErrors();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const missing: Record<string, string> = {};
    for (const name of ["who", "course"]) if (!form.get(name)) missing[name] = t("errors.required");
    if (Object.keys(missing).length) return setErrors(missing);
    setPending(true);
    const answer = await send({
      for_self: form.get("who") === "self",
      course: Number(form.get("course")),
      answers: readAnswers(form, institute.parts),
      agreed: form.get("agreed") === "on",
      language: locale === "hi" ? "hi" : "en",
    });
    setPending(false);
    if (answer.data) return onDone();
    setErrors(answer.fields ? fieldErrors(answer) : { form: problem(answer) });
  }

  // a course that was hidden after it was chosen stays chosen
  const courses =
    before && !institute.courses.some((course) => course.id === before.course)
      ? [...institute.courses, { id: before.course, name: before.course_name }]
      : institute.courses;
  return (
    <form onSubmit={onSubmit} noValidate className="max-w-xl space-y-8" data-testid="setu-register">
      <ErrorSummary errors={[...new Set(Object.values(errors))]} />
      <fieldset aria-describedby={errors.who ? "who-error" : undefined}>
        <legend className="text-lg font-semibold text-text">{t("register.who")}</legend>
        <Radio
          name="who"
          value="child"
          label={t("register.child")}
          defaultChecked={before ? !before.for_self : undefined}
        />
        <Radio
          name="who"
          value="self"
          label={t("register.self")}
          defaultChecked={before ? before.for_self : undefined}
        />
        {errors.who ? (
          <p id="who-error" className="text-sm font-medium text-danger">
            {errors.who}
          </p>
        ) : null}
      </fieldset>
      <CourseField courses={courses} value={before?.course} error={errors.course} />
      <AnswerFields
        parts={institute.parts}
        values={before?.answers}
        errors={errors}
        agreement={before?.agreed ? undefined : institute.agreement}
      />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" size="lg" loading={pending}>
          {submit}
        </Button>
        {children}
      </div>
    </form>
  );
}
