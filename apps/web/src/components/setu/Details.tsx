"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useState } from "react";
import { ErrorSummary, Notice, TextField } from "@/components/auth/fields";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Textarea } from "@/components/ui/input";
import { changeDetails } from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Part, useProblem } from "./parts";

const NAMES = ["city", "address", "phone", "teaches"] as const;
type Name = (typeof NAMES)[number];

/** `/institute/work/{slug}/details`: everybody reads them, the head corrects them; the name is ours to change (FR-011). */
export function Details() {
  const t = useTranslations("setu");
  const problem = useProblem();
  const { institute, setInstitute, reload, mayChange } = useInstitute();
  const [errors, setErrors] = useState<Partial<Record<Name | "form", string>>>({});
  const [saved, setSaved] = useState(false);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(NAMES.map((name) => [name, String(form.get(name) ?? "").trim()]));
    const found: typeof errors = {};
    for (const name of NAMES) if (!values[name]) found[name] = t("errors.required");
    setErrors(found);
    setSaved(false);
    if (Object.keys(found).length) return;
    setPending(true);
    const answer = await changeDetails(institute.slug, values);
    setPending(false);
    if (answer.data) {
      setInstitute(answer.data);
      return setSaved(true);
    }
    if (answer.fields?.phone) return setErrors({ phone: t("errors.phone") });
    setErrors({ form: problem(answer) });
    if (answer.status === 403 || answer.code === "paused") void reload();
  }

  if (!mayChange) {
    return (
      <Part title={t("details.title")}>
        <dl className="grid max-w-2xl gap-4">
          {NAMES.map((name) => (
            <div key={name}>
              <dt className="text-sm font-semibold text-muted">{t(`fields.${name}`)}</dt>
              <dd className="break-words text-text">{institute[name]}</dd>
            </div>
          ))}
        </dl>
      </Part>
    );
  }
  return (
    <Part title={t("details.title")}>
      <form onSubmit={onSubmit} noValidate className="max-w-xl space-y-5" aria-label={t("details.title")}>
        {saved ? <Notice>{t("saved")}</Notice> : null}
        <ErrorSummary errors={Object.values(errors)} />
        <TextField label={t("fields.name")} value={institute.name} readOnly hint={t("details.nameHint")} />
        <TextField
          label={t("fields.city")}
          name="city"
          maxLength={80}
          defaultValue={institute.city ?? ""}
          error={errors.city}
        />
        <TextField
          label={t("fields.address")}
          name="address"
          maxLength={300}
          defaultValue={institute.address ?? ""}
          error={errors.address}
        />
        <TextField
          label={t("fields.phone")}
          name="phone"
          type="tel"
          inputMode="tel"
          maxLength={32}
          defaultValue={institute.phone ?? ""}
          error={errors.phone}
        />
        <Field id="setu-teaches" label={t("fields.teaches")} error={errors.teaches}>
          {(control) => (
            <Textarea {...control} name="teaches" rows={3} maxLength={500} defaultValue={institute.teaches ?? ""} />
          )}
        </Field>
        <Button type="submit" size="lg" loading={pending}>
          {t("details.save")}
        </Button>
      </form>
    </Part>
  );
}
