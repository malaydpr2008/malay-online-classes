"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useId, useState } from "react";
import { TextField } from "@/components/auth/fields";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Field } from "@/components/ui/field";
import { Input, Select } from "@/components/ui/input";
import {
  addPaper,
  deletePaper,
  type Language,
  makeSlip,
  paperAddress,
  type Result,
  type Student,
  type StudentPaper,
  studentFormAddress,
} from "@/lib/setu";

type Run = <T>(change: () => Promise<Result<T>>, notice?: string) => Promise<Result<T>>;
type Props = { slug: string; student: Student; mayDesk: boolean; run: Run };

const PHOTOS = "image/jpeg,image/png,image/webp";
const MAX_BYTES = 5 * 1024 * 1024;
const MAX_PAPERS = 5;

export function save(file: Blob, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000); // a phone may ask first
}

/** Joining slip and filled-in form, in the language of the family (025 US5, FR-010). */
export function StudentPrint({ slug, student, mayDesk, run }: Props) {
  const t = useTranslations("setu.papers");
  const locale = useLocale();
  const [language, setLanguage] = useState<Language>(locale === "hi" ? "hi" : "en");
  const [pending, setPending] = useState(false);

  async function slip() {
    setPending(true);
    const { data } = await run(() => makeSlip(slug, student.id, language), t("slipMade"));
    setPending(false);
    if (data) save(data, `slip-${student.number}.pdf`);
  }

  return (
    <section aria-labelledby="print" className="space-y-4">
      <h3 id="print" className="text-lg font-semibold text-text">
        {t("print")}
      </h3>
      <p className="max-w-prose text-muted">{t("slipBody")}</p>
      <div className="flex flex-wrap items-end gap-3">
        <Field id="print-language" label={t("language")}>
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
        {mayDesk ? (
          <Button size="lg" loading={pending} onClick={() => void slip()}>
            {t("slip")}
          </Button>
        ) : null}
        <a
          href={studentFormAddress(slug, student.id, language)}
          className={buttonClasses({ variant: "outline", size: "lg" })}
        >
          {t("form")}
        </a>
      </div>
    </section>
  );
}

/** The photo and up to five papers of a student (025 FR-010). */
export function StudentPapers({ slug, student, mayDesk, run }: Props) {
  const t = useTranslations("setu.papers");
  const photo = student.papers.find((paper) => paper.kind === "photo");
  const papers = student.papers.filter((paper) => paper.kind === "paper");
  const remove = (paper: StudentPaper, name: string) =>
    mayDesk ? (
      <Button
        variant="ghost"
        aria-label={t("deleteNamed", { name })}
        onClick={() => void run(() => deletePaper(slug, student.id, paper.id), t("deleted"))}
      >
        {t("delete")}
      </Button>
    ) : null;

  return (
    <section aria-labelledby="papers" className="space-y-4">
      <h3 id="papers" className="text-lg font-semibold text-text">
        {t("title")}
      </h3>
      {photo ? (
        <div className="flex flex-wrap items-center gap-4">
          {/* eslint-disable-next-line @next/next/no-img-element -- a private file of this institute */}
          <img
            src={paperAddress(slug, student.id, photo.id)}
            alt={t("photoOf", { name: student.name })}
            width={120}
            height={144}
            className="h-36 w-30 rounded-lg border border-border object-cover"
          />
          {remove(photo, t("photo"))}
        </div>
      ) : null}
      {papers.length ? (
        <ul className="max-w-xl space-y-3" data-testid="setu-papers">
          {papers.map((paper) => (
            <li
              key={paper.id}
              className={cardClasses({ className: "flex flex-wrap items-center justify-between gap-3 p-4" })}
            >
              <a
                href={paperAddress(slug, student.id, paper.id)}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-11 min-w-0 items-center font-semibold break-words text-text underline"
              >
                {paper.name || t("paper")}
              </a>
              {remove(paper, paper.name || t("paper"))}
            </li>
          ))}
        </ul>
      ) : null}
      {mayDesk ? (
        <div className="grid items-start gap-4 sm:grid-cols-2">
          <Upload
            key={`photo-${photo?.id}`}
            slug={slug}
            student={student}
            run={run}
            kind="photo"
            label={t(photo ? "newPhoto" : "addPhoto")}
          />
          {papers.length < MAX_PAPERS ? (
            <Upload
              key={`paper-${papers.at(-1)?.id}`}
              slug={slug}
              student={student}
              run={run}
              kind="paper"
              label={t("addPaper")}
            />
          ) : (
            <p className="text-text">{t("full")}</p>
          )}
        </div>
      ) : null}
    </section>
  );
}

function Upload({
  slug,
  student,
  run,
  kind,
  label,
}: Omit<Props, "mayDesk"> & { kind: StudentPaper["kind"]; label: string }) {
  const t = useTranslations("setu");
  const id = useId();
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);
  const isPhoto = kind === "photo";

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const file = form.get("file");
    if (!(file instanceof File) || !file.size) return setError(t("errors.required"));
    if (file.size > MAX_BYTES) return setError(t("errors.paper_too_large"));
    setError(undefined);
    form.set("kind", kind);
    setPending(true);
    await run(() => addPaper(slug, student.id, form), t("saved"));
    setPending(false);
  }

  return (
    <form
      onSubmit={onSubmit}
      noValidate
      aria-label={label}
      className={cardClasses({ variant: "outlined", className: "space-y-4 p-5" })}
    >
      <h4 className="font-semibold text-text">{label}</h4>
      {isPhoto ? null : <TextField label={t("papers.name")} hint={t("papers.nameHint")} name="name" maxLength={80} />}
      <Field
        id={`${id}-file`}
        label={t(isPhoto ? "papers.photo" : "papers.file")}
        help={t(isPhoto ? "papers.photoHint" : "papers.fileHint")}
        error={error}
      >
        {(control) => (
          <Input {...control} name="file" type="file" accept={isPhoto ? PHOTOS : `${PHOTOS},application/pdf`} />
        )}
      </Field>
      <Button type="submit" loading={pending}>
        {t("details.save")}
      </Button>
    </form>
  );
}
