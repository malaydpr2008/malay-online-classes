"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useEffect, useState } from "react";
import { TextField } from "@/components/auth/fields";
import { Button, buttonClasses } from "@/components/ui/button";
import { Radio } from "@/components/ui/choice";
import { Field } from "@/components/ui/field";
import { Input, Select } from "@/components/ui/input";
import { Link, useRouter } from "@/i18n/navigation";
import {
  getStudent,
  getStudents,
  type Language,
  makeReceipt,
  PAYMENT_WAYS,
  type PaymentWay,
  type StudentRow,
} from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, Said, useChange, useFieldErrors } from "./parts";

type Chosen = { id: number; name: string; number: string };

/** Today in India, as the date field wants it. */
function today(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata" }).format(new Date());
}

/**
 * `/institute/work/{slug}/documents/new`: a receipt in one screen (026 US1). Choosing a student fills in who paid; the number, the
 * amount in words and the PDF come from the API.
 */
export function ReceiptForm({ student: first }: { student?: number }) {
  const t = useTranslations("setu.documents");
  const locale = useLocale();
  const router = useRouter();
  const fieldErrors = useFieldErrors();
  const { institute, reload } = useInstitute();
  const slug = institute.slug;
  const [chosen, setChosen] = useState<Chosen | null>(null);
  const [from, setFrom] = useState("");
  const [way, setWay] = useState<PaymentWay>("cash");
  const [language, setLanguage] = useState<Language>(locale === "hi" ? "hi" : "en");
  const [q, setQ] = useState("");
  const [matches, setMatches] = useState<StudentRow[]>([]);
  const [loading, setLoading] = useState(first !== undefined);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);
  const { run, ...said } = useChange(reload, async () => undefined);

  function take(data: Awaited<ReturnType<typeof getStudent>>["data"]) {
    setLoading(false);
    if (!data) return;
    setChosen({ id: data.id, name: data.name, number: data.number });
    const parent = data.answers.parent1_name;
    setFrom(typeof parent === "string" && parent ? parent : data.name);
    setMatches([]);
    setQ("");
  }

  async function choose(id: number) {
    take((await getStudent(slug, id)).data);
  }

  useEffect(() => {
    if (first !== undefined) void getStudent(slug, first).then(({ data }) => take(data));
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, for the student the page was opened with
  }, [first]);

  useEffect(() => {
    const typed = q.trim();
    if (typed.length < 2) return;
    const wait = setTimeout(() => {
      void getStudents(slug, { q: typed }).then(({ data }) => setMatches(data?.rows.slice(0, 5) ?? []));
    }, 300);
    return () => clearTimeout(wait);
  }, [q, slug]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPending(true);
    const answer = await run(() =>
      makeReceipt(slug, {
        student: chosen?.id ?? null,
        received_from: from.trim(),
        purpose: String(form.get("purpose") ?? "").trim(),
        rupees: Number(form.get("rupees") ?? 0),
        way,
        reference: String(form.get("reference") ?? "").trim(),
        date: String(form.get("date") ?? "") || undefined,
        language,
      }),
    );
    setPending(false);
    setErrors(fieldErrors(answer));
    if (answer.data) router.push(`/institute/work/${slug}/documents/${answer.data.id}?made=1`);
  }

  if (loading) return <Loading />;
  return (
    <Part title={t("newReceipt")} intro={t("receiptIntro")}>
      <Said {...said} />
      <form onSubmit={submit} noValidate className="max-w-xl space-y-5" aria-label={t("newReceipt")}>
        <fieldset className="space-y-3">
          <legend className="text-sm font-semibold text-text">{t("student")}</legend>
          {chosen ? (
            <p className="flex flex-wrap items-center gap-3 text-text">
              <span className="font-semibold">
                {chosen.name} · {chosen.number}
              </span>
              <Button variant="ghost" onClick={() => setChosen(null)}>
                {t("otherStudent")}
              </Button>
            </p>
          ) : (
            <>
              <Field id="receipt-find" label={t("findStudent")} help={t("findStudentHint")}>
                {(control) => (
                  <Input
                    {...control}
                    type="search"
                    value={q}
                    onChange={(event) => setQ(event.target.value)}
                    controlSize="lg"
                    autoComplete="off"
                  />
                )}
              </Field>
              {q.trim().length >= 2 && matches.length ? (
                <ul className="space-y-2" aria-label={t("matches")}>
                  {matches.map((row) => (
                    <li key={row.id}>
                      <Button variant="outline" size="lg" onClick={() => void choose(row.id)}>
                        {row.name} · {row.number}
                      </Button>
                    </li>
                  ))}
                </ul>
              ) : null}
            </>
          )}
        </fieldset>
        <TextField
          label={t("receivedFrom")}
          name="received_from"
          value={from}
          onChange={(event) => setFrom(event.target.value)}
          maxLength={120}
          required
          error={errors.received_from}
        />
        <TextField
          label={t("purpose")}
          hint={t("purposeHint")}
          name="purpose"
          maxLength={200}
          required
          error={errors.purpose}
        />
        <TextField
          label={t("rupees")}
          hint={t("rupeesHint")}
          name="rupees"
          type="number"
          inputMode="numeric"
          min={1}
          max={1000000}
          step={1}
          required
          error={errors.rupees}
        />
        <fieldset>
          <legend className="text-sm font-semibold text-text">{t("way")}</legend>
          <div className="grid gap-1 sm:grid-cols-2">
            {PAYMENT_WAYS.map((one) => (
              <Radio
                key={one}
                name="way"
                value={one}
                label={t(`ways.${one}`)}
                checked={way === one}
                onChange={() => setWay(one)}
              />
            ))}
          </div>
        </fieldset>
        {way === "cash" ? null : (
          <TextField
            label={t("reference")}
            hint={t("referenceHint")}
            name="reference"
            maxLength={40}
            error={errors.reference}
          />
        )}
        <TextField
          label={t("date")}
          hint={t("dateHint")}
          name="date"
          type="date"
          defaultValue={today()}
          max={today()}
          error={errors.date}
        />
        <Field id="receipt-language" label={t("language")}>
          {(control) => (
            <Select
              {...control}
              controlSize="lg"
              value={language}
              onChange={(event) => setLanguage(event.target.value === "hi" ? "hi" : "en")}
            >
              <option value="hi">हिन्दी</option>
              <option value="en">English</option>
            </Select>
          )}
        </Field>
        <div className="flex flex-wrap gap-3">
          <Button type="submit" size="lg" loading={pending}>
            {t("make")}
          </Button>
          <Link
            href={`/institute/work/${slug}/documents`}
            prefetch={false}
            className={buttonClasses({ variant: "outline", size: "lg" })}
          >
            {t("back")}
          </Link>
        </div>
      </form>
    </Part>
  );
}
