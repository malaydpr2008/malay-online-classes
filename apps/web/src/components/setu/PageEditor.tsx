"use client";

import { useTranslations } from "next-intl";
import { type ChangeEvent, useEffect, useId, useState } from "react";
import { ErrorSummary, Notice, TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/choice";
import { Field } from "@/components/ui/field";
import { Input, Textarea } from "@/components/ui/input";
import { Link } from "@/i18n/navigation";
import {
  addPageFile,
  getPage,
  type InstitutePage,
  type PageContent,
  pagePictureAddress,
  type Result,
  savePage,
  sendPage,
} from "@/lib/setu";
import { InstituteFace } from "./InstituteFace";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, useProblem } from "./parts";

const PHOTOS = "image/jpeg,image/png,image/webp";
const MAX_BYTES = 5 * 1024 * 1024;
const MAX_PICTURES = 8;
const MAX_TEACHERS = 20;

/** `/institute/work/{slug}/page` (025 US5): written here, looked at by the owner, then public. */
export function PageEditor() {
  const t = useTranslations("setu");
  const { institute } = useInstitute();
  const [found, setFound] = useState<InstitutePage | "failed" | null>(null);

  useEffect(() => {
    void getPage(institute.slug).then(({ data }) => setFound(data ?? "failed"));
  }, [institute.slug]);

  return (
    <Part title={t("shell.nav.page")} intro={t("page.intro")}>
      {found === null ? (
        <Loading />
      ) : found === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : (
        <Editor first={found} />
      )}
    </Part>
  );
}

const LOOKS = { draft: "info", waiting: "info", live: "success", returned: "warning" } as const;

function Editor({ first }: { first: InstitutePage }) {
  const t = useTranslations("setu");
  const problem = useProblem();
  const { institute, reload } = useInstitute();
  const { slug } = institute;
  const may = institute.status === "approved";
  const [page, setPage] = useState(first);
  const [content, setContent] = useState<PageContent>(first.content);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string>();
  const [pending, setPending] = useState<"save" | "send" | "file" | null>(null);
  const [preview, setPreview] = useState(false);

  const change = (values: Partial<PageContent>) => setContent((before) => ({ ...before, ...values }));
  const picture = (id: number) => pagePictureAddress(slug, id);

  function refused(answer: Result<unknown>) {
    if (answer.status === 403 || answer.code === "paused") void reload();
    if (answer.fields?.whatsapp) setErrors({ whatsapp: t("errors.phone") });
    else if (answer.fields?.teachers_agreed) setErrors({ teachers: t("page.agreedMissing") });
    else setErrors({ form: problem(answer) });
  }

  /** Empty rows are left out; a picture needs its words, because some people can't see it. */
  async function save(send: boolean) {
    setNotice(undefined);
    const body = { ...content, teachers: content.teachers.filter((teacher) => teacher.name.trim()) };
    const missing: Record<string, string> = {};
    if (send && !body.about.trim()) missing.about = t("errors.required");
    if (body.pictures.some((one) => !one.text.trim())) missing.pictures = t("page.textMissing");
    if (body.teachers.length && !body.teachers_agreed) missing.teachers = t("page.agreedMissing");
    setErrors(missing);
    if (Object.keys(missing).length) return;
    setPending(send ? "send" : "save");
    let answer = await savePage(slug, body);
    if (answer.data) {
      setPage(answer.data);
      setContent(answer.data.content);
      if (send) answer = await sendPage(slug);
    }
    setPending(null);
    if (!answer.data) return refused(answer);
    setPage(answer.data);
    setNotice(t(send ? "page.sent" : "saved"));
  }

  async function upload(event: ChangeEvent<HTMLInputElement>, kind: "logo" | "picture") {
    const input = event.target;
    const file = input.files?.[0];
    if (!file) return;
    setNotice(undefined);
    const where = kind === "logo" ? "logo" : "pictures";
    if (file.size > MAX_BYTES) return setErrors({ [where]: t("errors.too_large") });
    setPending("file");
    const answer = await addPageFile(slug, kind, file);
    input.value = ""; // the same file can be chosen again
    setPending(null);
    if (!answer.data) return setErrors({ [where]: problem(answer) });
    const { id } = answer.data;
    setErrors({});
    if (kind === "logo") change({ logo: id });
    else setContent((before) => ({ ...before, pictures: [...before.pictures, { id, text: "" }] }));
  }

  const open = (
    <Link href={`/institute/${slug}`} prefetch={false} className="font-semibold underline">
      {t("page.see")}
    </Link>
  );
  const box = cardClasses({ variant: "outlined", className: "space-y-4 p-5" });
  return (
    <>
      <div data-testid="setu-page-state">
        <Alert variant={LOOKS[page.state]}>
          {t(`page.states.${page.state}`, { reason: page.reason })}{" "}
          {page.public ? (
            <>
              {page.state === "live" ? null : `${t("page.oldStays")} `}
              {open}
            </>
          ) : null}
        </Alert>
      </div>
      {notice ? <Notice>{notice}</Notice> : null}
      <ErrorSummary errors={[...new Set(Object.values(errors))]} />
      <fieldset disabled={!may} className="max-w-2xl space-y-8" aria-label={t("shell.nav.page")}>
        <div className="space-y-5">
          <Field id="page-about" label={t("page.about")} help={t("page.aboutHint")} error={errors.about}>
            {(control) => (
              <Textarea
                {...control}
                rows={8}
                maxLength={3000}
                value={content.about}
                onChange={(event) => change({ about: event.target.value })}
              />
            )}
          </Field>
          <TextField
            label={t("page.hours")}
            hint={t("page.hoursHint")}
            maxLength={200}
            value={content.hours}
            onChange={(event) => change({ hours: event.target.value })}
          />
          <TextField
            label={t("page.whatsapp")}
            hint={t("page.whatsappHint")}
            type="tel"
            inputMode="tel"
            maxLength={32}
            value={content.whatsapp}
            error={errors.whatsapp}
            onChange={(event) => change({ whatsapp: event.target.value })}
          />
        </div>

        <section aria-labelledby="page-logo-title" className={box}>
          <h3 id="page-logo-title" className="text-lg font-semibold text-text">
            {t("page.logo")}
          </h3>
          {content.logo ? (
            <div className="flex flex-wrap items-center gap-4">
              {/* eslint-disable-next-line @next/next/no-img-element -- a private file until the page is public */}
              <img
                src={picture(content.logo)}
                alt={t("page.logo")}
                width={96}
                height={96}
                className="size-24 rounded-xl border border-border bg-surface object-contain p-1"
              />
              <Button variant="ghost" aria-label={t("page.removeLogo")} onClick={() => change({ logo: null })}>
                {t("people.remove")}
              </Button>
            </div>
          ) : null}
          <FileField
            label={t(content.logo ? "page.newLogo" : "page.addLogo")}
            error={errors.logo}
            onChange={(event) => void upload(event, "logo")}
          />
        </section>

        <section aria-labelledby="page-pictures-title" className={box}>
          <h3 id="page-pictures-title" className="text-lg font-semibold text-text">
            {t("face.pictures")}
          </h3>
          <p className="text-muted">{t("page.picturesHint")}</p>
          {content.pictures.length ? (
            <ul className="space-y-5" data-testid="setu-page-pictures">
              {content.pictures.map((one, index) => (
                <li key={one.id} className="flex flex-wrap items-end gap-4">
                  {/* eslint-disable-next-line @next/next/no-img-element -- as above */}
                  <img
                    src={picture(one.id)}
                    alt={one.text}
                    width={160}
                    height={120}
                    className="h-30 w-40 rounded-lg border border-border object-cover"
                  />
                  <div className="min-w-56 flex-1">
                    <TextField
                      label={t("page.pictureText", { number: index + 1 })}
                      maxLength={150}
                      value={one.text}
                      onChange={(event) =>
                        change({
                          pictures: content.pictures.map((other) =>
                            other.id === one.id ? { ...other, text: event.target.value } : other,
                          ),
                        })
                      }
                    />
                  </div>
                  <Button
                    variant="ghost"
                    aria-label={t("page.removePicture", { number: index + 1 })}
                    onClick={() => change({ pictures: content.pictures.filter((other) => other.id !== one.id) })}
                  >
                    {t("people.remove")}
                  </Button>
                </li>
              ))}
            </ul>
          ) : null}
          {content.pictures.length < MAX_PICTURES ? (
            <FileField
              label={t("page.addPicture")}
              error={errors.pictures}
              onChange={(event) => void upload(event, "picture")}
            />
          ) : null}
        </section>

        <section aria-labelledby="page-teachers-title" className={box}>
          <h3 id="page-teachers-title" className="text-lg font-semibold text-text">
            {t("face.teachers")}
          </h3>
          {content.teachers.map((teacher, index) => {
            const put = (values: Partial<typeof teacher>) =>
              change({ teachers: content.teachers.map((row, i) => (i === index ? { ...row, ...values } : row)) });
            return (
              <div key={index} className="flex flex-wrap items-end gap-4">
                <div className="min-w-48 flex-1">
                  <TextField
                    label={t("page.teacherName", { number: index + 1 })}
                    maxLength={80}
                    value={teacher.name}
                    onChange={(event) => put({ name: event.target.value })}
                  />
                </div>
                <div className="min-w-48 flex-1">
                  <TextField
                    label={t("page.teacherTeaches", { number: index + 1 })}
                    maxLength={120}
                    value={teacher.teaches ?? ""}
                    onChange={(event) => put({ teaches: event.target.value })}
                  />
                </div>
                <Button
                  variant="ghost"
                  aria-label={t("page.removeTeacher", { number: index + 1 })}
                  onClick={() => change({ teachers: content.teachers.filter((_, i) => i !== index) })}
                >
                  {t("people.remove")}
                </Button>
              </div>
            );
          })}
          {content.teachers.length < MAX_TEACHERS ? (
            <Button
              variant="outline"
              onClick={() => change({ teachers: [...content.teachers, { name: "", teaches: "" }] })}
            >
              {t("page.addTeacher")}
            </Button>
          ) : null}
          {content.teachers.length ? (
            <div>
              <Checkbox
                label={t("page.agreed")}
                checked={content.teachers_agreed}
                onChange={(event) => change({ teachers_agreed: event.target.checked })}
              />
              {errors.teachers ? <p className="text-sm font-medium text-danger">{errors.teachers}</p> : null}
            </div>
          ) : null}
        </section>

        {may ? (
          <div className="flex flex-wrap gap-3">
            <Button size="lg" loading={pending === "send"} disabled={pending !== null} onClick={() => void save(true)}>
              {t("page.send")}
            </Button>
            <Button
              variant="outline"
              size="lg"
              loading={pending === "save"}
              disabled={pending !== null}
              onClick={() => void save(false)}
            >
              {t("page.save")}
            </Button>
          </div>
        ) : null}
      </fieldset>
      <section aria-labelledby="page-preview" className="space-y-4">
        <h3 id="page-preview" className="text-lg font-semibold text-text">
          {t("page.preview")}
        </h3>
        <Button variant="outline" aria-expanded={preview} onClick={() => setPreview(!preview)}>
          {t(preview ? "page.previewHide" : "page.previewShow")}
        </Button>
        {preview ? (
          <div className={cardClasses({ className: "p-5 sm:p-8" })} data-testid="setu-page-preview">
            <InstituteFace
              name={institute.name}
              city={institute.city ?? ""}
              page={page.shown}
              picture={picture}
              preview
            />
          </div>
        ) : null}
        <p className="text-sm text-muted">{t("page.follows")}</p>
      </section>
    </>
  );
}

function FileField({
  label,
  error,
  onChange,
}: {
  label: string;
  error?: string;
  onChange: (event: ChangeEvent<HTMLInputElement>) => void;
}) {
  const t = useTranslations("setu.papers");
  return (
    <Field id={`${useId()}-file`} label={label} help={t("photoHint")} error={error}>
      {(control) => <Input {...control} type="file" accept={PHOTOS} onChange={onChange} />}
    </Field>
  );
}
