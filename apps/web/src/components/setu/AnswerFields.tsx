"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { Checkbox } from "@/components/ui/choice";
import { Field } from "@/components/ui/field";
import { Input, Select, Textarea } from "@/components/ui/input";
import type { Answers, Course, FormItem, FormPart } from "@/lib/setu";

// The registration form of slice 025. Its fields, words and limits come from the API (`setu/form.py`), so the website,
// the counter and the printed page never differ.

const GROWN_UP = 18;
type Words = { en: string; hi: string };

/** The words of the form in the page's language. */
export function useWords() {
  const hindi = useLocale() === "hi";
  return (words: Words) => (hindi ? words.hi : words.en);
}

/** Only to show or hide the parent's agreement while typing; the API decides. */
function isChild(born: string): boolean {
  const day = new Date(`${born}T00:00:00`);
  if (Number.isNaN(day.getTime())) return false;
  return new Date(day.getFullYear() + GROWN_UP, day.getMonth(), day.getDate()) > new Date();
}

/** What stands in the form, ready for the API. */
export function readAnswers(form: FormData, parts: readonly FormPart[]): Answers {
  const answers: Answers = {};
  for (const { key, kind } of parts.flatMap((part) => part.items)) {
    const typed = String(form.get(key) ?? "").trim();
    if (typed) answers[key] = kind === "yes_no" ? typed === "yes" : typed;
  }
  return answers;
}

export function AnswerFields({
  parts,
  values = {},
  errors,
  agreement,
}: {
  parts: readonly FormPart[];
  values?: Answers;
  errors: Record<string, string>;
  /** Left out where the agreement was given before. */
  agreement?: Words;
}) {
  const t = useTranslations("setu.form");
  const words = useWords();
  const [child, setChild] = useState(isChild(String(values.born ?? "")));
  const needed = (item: FormItem) => item.required || (child && item.key === "parent1_name");
  return (
    <>
      {parts.map((part) => (
        <fieldset key={part.key} className="space-y-4">
          <legend className="mb-3 text-lg font-semibold text-text">{words(part.label)}</legend>
          {part.items.map((item) => (
            <Field
              key={item.key}
              id={`answer-${item.key}`}
              label={words(item.label)}
              marker={needed(item) ? undefined : t("optional")}
              error={errors[item.key]}
            >
              {(control) => (
                <Answer
                  item={item}
                  value={values[item.key]}
                  control={{ ...control, "aria-required": needed(item) || undefined }}
                  onBorn={setChild}
                />
              )}
            </Field>
          ))}
        </fieldset>
      ))}
      {child && agreement ? (
        <div>
          <Checkbox name="agreed" label={words(agreement)} aria-invalid={errors.agreed ? true : undefined} />
          {errors.agreed ? <p className="text-sm font-medium text-danger">{errors.agreed}</p> : null}
        </div>
      ) : null}
    </>
  );
}

type Control = { id: string; "aria-describedby"?: string; "aria-invalid"?: true; "aria-required"?: true };

function Answer({
  item,
  value,
  control,
  onBorn,
}: {
  item: FormItem;
  value: unknown;
  control: Control;
  onBorn: (child: boolean) => void;
}) {
  const t = useTranslations("setu.form");
  const words = useWords();
  const before = typeof value === "boolean" ? (value ? "yes" : "no") : String(value ?? "");
  const common = { ...control, name: item.key, defaultValue: before };
  switch (item.kind) {
    case "choice":
    case "yes_no":
      return (
        <Select {...common} controlSize="lg">
          <option value="">{t("choose")}</option>
          {item.kind === "yes_no" ? (
            <>
              <option value="yes">{t("yes")}</option>
              <option value="no">{t("no")}</option>
            </>
          ) : (
            item.choices.map((choice) => (
              <option key={choice.value} value={choice.value}>
                {words(choice.label)}
              </option>
            ))
          )}
        </Select>
      );
    case "long":
      return <Textarea {...common} rows={3} maxLength={item.max} />;
    case "date":
      return (
        <Input {...common} type="date" controlSize="lg" onChange={(event) => onBorn(isChild(event.target.value))} />
      );
    case "phone":
      return <Input {...common} type="tel" inputMode="tel" maxLength={20} autoComplete="off" controlSize="lg" />;
    default:
      return <Input {...common} maxLength={item.max} autoComplete="off" controlSize="lg" />;
  }
}

/** The course of the form: a choice of its own, because each institute has others. */
export function CourseField({
  courses,
  value,
  error,
}: {
  courses: readonly Pick<Course, "id" | "name">[];
  value?: number;
  error?: string;
}) {
  const t = useTranslations("setu.form");
  return (
    <Field id="answer-course" label={t("course")} error={error}>
      {(control) => (
        <Select
          {...control}
          name="course"
          defaultValue={value ?? (courses.length === 1 ? courses[0]!.id : "")}
          controlSize="lg"
        >
          <option value="">{t("choose")}</option>
          {courses.map((course) => (
            <option key={course.id} value={course.id}>
              {course.name}
            </option>
          ))}
        </Select>
      )}
    </Field>
  );
}

/** The filled-in form to read: what was left empty is left out. */
export function AnswerList({ parts, answers }: { parts: readonly FormPart[]; answers: Answers }) {
  const t = useTranslations("setu.form");
  const words = useWords();
  const locale = useLocale();

  function shown(item: FormItem): string {
    const value = answers[item.key];
    if (typeof value === "boolean") return t(value ? "yes" : "no");
    const text = String(value ?? "");
    if (!text) return "";
    if (item.kind === "date") {
      const format = new Intl.DateTimeFormat(locale === "hi" ? "hi-IN" : "en-IN", { dateStyle: "long" });
      return format.format(new Date(`${text}T00:00:00`));
    }
    const choice = item.choices.find((one) => one.value === text);
    return choice ? words(choice.label) : text;
  }

  return (
    <div className="space-y-6" data-testid="setu-answers">
      {parts.map((part) => {
        const items = part.items.filter((item) => shown(item));
        if (!items.length) return null;
        return (
          <section key={part.key} className="space-y-2">
            <h3 className="text-base font-semibold text-text">{words(part.label)}</h3>
            <dl className="grid gap-x-6 gap-y-3 sm:grid-cols-2">
              {items.map((item) => (
                <div key={item.key} className="min-w-0">
                  <dt className="text-sm text-muted">{words(item.label)}</dt>
                  <dd className="break-words text-text">
                    {item.kind === "phone" ? (
                      <a
                        href={`tel:${shown(item)}`}
                        className="inline-flex min-h-11 items-center font-semibold underline"
                      >
                        {shown(item)}
                      </a>
                    ) : (
                      shown(item)
                    )}
                  </dd>
                </div>
              ))}
            </dl>
          </section>
        );
      })}
    </div>
  );
}
