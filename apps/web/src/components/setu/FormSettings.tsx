"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useEffect, useState } from "react";
import { ErrorSummary, Notice, TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/choice";
import { Field } from "@/components/ui/field";
import { Select } from "@/components/ui/input";
import { Link } from "@/i18n/navigation";
import { changeForm, getForm, type InstituteForm, type Question } from "@/lib/setu";
import { useWords } from "./AnswerFields";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, useProblem } from "./parts";

const KINDS = ["text", "yes_no", "choice"] as const;
const MAX_QUESTIONS = 10;

/** `/institute/work/{slug}/form` (025 FR-004): the head leaves out optional fields and adds questions of their own. */
export function FormSettings() {
  const t = useTranslations("setu");
  const { institute, mayChange } = useInstitute();
  const [form, setForm] = useState<InstituteForm | "failed" | null>(null);

  useEffect(() => {
    void getForm(institute.slug).then(({ data }) => setForm(data ?? "failed"));
  }, [institute.slug]);

  return (
    <Part title={t("formSettings.title")} intro={t("formSettings.intro")}>
      {form === null ? (
        <Loading />
      ) : form === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : (
        <Settings slug={institute.slug} form={form} mayChange={mayChange} />
      )}
      <Link
        href={`/institute/work/${institute.slug}/registrations`}
        prefetch={false}
        className={buttonClasses({ variant: "outline" })}
      >
        {t("registrations.back")}
      </Link>
    </Part>
  );
}

type Row = Question & { id: number };

function Settings({ slug, form, mayChange }: { slug: string; form: InstituteForm; mayChange: boolean }) {
  const t = useTranslations("setu.formSettings");
  const common = useTranslations("setu");
  const words = useWords();
  const problem = useProblem();
  const [hidden, setHidden] = useState(() => new Set(form.hidden));
  const [rows, setRows] = useState<Row[]>(() => form.questions.map((question, id) => ({ ...question, id })));
  const [said, setSaid] = useState<{ saved?: boolean; error?: string }>({});
  const [pending, setPending] = useState(false);

  function change(id: number, values: Partial<Question>) {
    setRows(rows.map((row) => (row.id === id ? { ...row, ...values } : row)));
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaid({});
    if (rows.some((row) => !row.en.trim() && !row.hi?.trim())) return setSaid({ error: t("wordsMissing") });
    setPending(true);
    const questions = rows.map(({ key, kind, en, hi, choices }) => ({
      key,
      kind,
      en: en.trim() || hi!.trim(),
      hi: hi?.trim() ?? "",
      choices: (choices ?? []).map((choice) => choice.trim()).filter(Boolean),
    }));
    const answer = await changeForm(slug, { hidden: [...hidden], questions });
    setPending(false);
    if (!answer.data) {
      const code = answer.fields?.questions?.[0];
      return setSaid({ error: problem(typeof code === "string" ? { code, status: 400 } : answer) });
    }
    setRows(answer.data.questions.map((question, id) => ({ ...question, id })));
    setSaid({ saved: true });
  }

  return (
    <form onSubmit={onSubmit} noValidate className="max-w-2xl space-y-8" aria-label={t("title")}>
      {said.saved ? <Notice>{common("saved")}</Notice> : null}
      <ErrorSummary errors={said.error ? [said.error] : []} />
      <section className="space-y-4">
        <h3 className="text-lg font-semibold text-text">{t("fields")}</h3>
        <p className="text-muted">{t("fieldsIntro")}</p>
        {form.everything.map((part) => (
          <fieldset key={part.key} disabled={!mayChange}>
            <legend className="text-sm font-semibold text-text">{words(part.label)}</legend>
            <div className="grid gap-x-6 sm:grid-cols-2">
              {part.items.map((item) => {
                const may = form.can_hide.includes(item.key);
                return (
                  <Checkbox
                    key={item.key}
                    label={words(item.label)}
                    hint={may ? undefined : t("always")}
                    disabled={!may}
                    checked={!hidden.has(item.key)}
                    onChange={(event) => {
                      const next = new Set(hidden);
                      if (event.target.checked) next.delete(item.key);
                      else next.add(item.key);
                      setHidden(next);
                    }}
                  />
                );
              })}
            </div>
          </fieldset>
        ))}
      </section>
      <section className="space-y-4">
        <h3 className="text-lg font-semibold text-text">{t("questions")}</h3>
        <p className="text-muted">{t("questionsIntro")}</p>
        {rows.map((row, index) => (
          <fieldset
            key={row.id}
            disabled={!mayChange}
            className={cardClasses({ variant: "outlined", className: "space-y-4 p-5" })}
          >
            <legend className="px-1 font-semibold text-text">{t("question", { number: index + 1 })}</legend>
            <TextField
              label={t("english")}
              maxLength={200}
              value={row.en}
              onChange={(event) => change(row.id, { en: event.target.value })}
            />
            <TextField
              label={t("hindi")}
              maxLength={200}
              value={row.hi ?? ""}
              onChange={(event) => change(row.id, { hi: event.target.value })}
            />
            <Field id={`kind-${row.id}`} label={t("kind")}>
              {(control) => (
                <Select
                  {...control}
                  value={row.kind}
                  onChange={(event) => change(row.id, { kind: event.target.value as Question["kind"] })}
                >
                  {KINDS.map((kind) => (
                    <option key={kind} value={kind}>
                      {t(`kinds.${kind}`)}
                    </option>
                  ))}
                </Select>
              )}
            </Field>
            {row.kind === "choice" ? (
              <TextField
                label={t("choices")}
                hint={t("choicesHint")}
                maxLength={700}
                value={(row.choices ?? []).join(",")}
                onChange={(event) => change(row.id, { choices: event.target.value.split(",") })}
              />
            ) : null}
            {mayChange ? (
              <Button
                variant="ghost"
                aria-label={t("removeNamed", { number: index + 1 })}
                onClick={() => setRows(rows.filter((other) => other.id !== row.id))}
              >
                {common("people.remove")}
              </Button>
            ) : null}
          </fieldset>
        ))}
        {mayChange && rows.length < MAX_QUESTIONS ? (
          <Button
            variant="outline"
            onClick={() =>
              setRows([
                ...rows,
                { id: Math.max(-1, ...rows.map((row) => row.id)) + 1, en: "", hi: "", kind: "text", choices: [] },
              ])
            }
          >
            {t("addQuestion")}
          </Button>
        ) : null}
      </section>
      {mayChange ? (
        <Button type="submit" size="lg" loading={pending}>
          {common("details.save")}
        </Button>
      ) : null}
    </form>
  );
}
