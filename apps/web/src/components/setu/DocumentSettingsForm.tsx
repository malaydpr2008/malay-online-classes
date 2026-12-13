"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useEffect, useState } from "react";
import { TextField } from "@/components/auth/fields";
import { Button, buttonClasses } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/choice";
import { Link } from "@/i18n/navigation";
import {
  DOCUMENT_KINDS,
  type DocumentKind,
  type DocumentSettings,
  getDocumentSettings,
  saveDocumentSettings,
} from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, Said, useChange, useFieldErrors } from "./parts";

/** `/institute/work/{slug}/documents/settings`: who signs, and which papers the institute uses (026 FR-007). */
export function DocumentSettingsForm() {
  const t = useTranslations("setu.documents");
  const fieldErrors = useFieldErrors();
  const { institute, reload, mayChange } = useInstitute();
  const slug = institute.slug;
  const [found, setFound] = useState<DocumentSettings | null>(null);
  const [kinds, setKinds] = useState<DocumentKind[]>([]);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const load = () =>
    getDocumentSettings(slug).then(({ data }) => {
      if (!data) return;
      setFound(data);
      setKinds(data.kinds);
    });
  const { run, ...said } = useChange(reload, load);

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once per institute
  }, [slug]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (name: string) => String(form.get(name) ?? "").trim();
    const answer = await run(
      () =>
        saveDocumentSettings(slug, {
          signer_name: value("signer_name"),
          signer_title: value("signer_title"),
          receipt_note: value("receipt_note"),
          kinds,
        }),
      t("settingsSaved"),
    );
    setErrors(fieldErrors(answer));
  }

  if (found === null) return <Loading />;
  return (
    <Part title={t("settings")} intro={t("settingsIntro")}>
      <Said {...said} />
      <form onSubmit={save} noValidate className="max-w-xl space-y-5" aria-label={t("settings")}>
        <fieldset disabled={!mayChange} className="space-y-5">
          <TextField
            label={t("signerName")}
            hint={t("signerNameHint")}
            name="signer_name"
            defaultValue={found.signer_name}
            maxLength={80}
            error={errors.signer_name}
          />
          <TextField
            label={t("signerTitle")}
            hint={t("signerTitleHint")}
            name="signer_title"
            defaultValue={found.signer_title}
            maxLength={60}
            error={errors.signer_title}
          />
          <TextField
            label={t("receiptNote")}
            hint={t("receiptNoteHint")}
            name="receipt_note"
            defaultValue={found.receipt_note}
            maxLength={200}
            error={errors.receipt_note}
          />
          <fieldset>
            <legend className="text-sm font-semibold text-text">{t("kindsUsed")}</legend>
            {DOCUMENT_KINDS.map((kind) => (
              <Checkbox
                key={kind}
                label={t(`kinds.${kind}`)}
                hint={t(`kindHints.${kind}`)}
                checked={kinds.includes(kind)}
                onChange={(event) =>
                  setKinds(event.target.checked ? [...kinds, kind] : kinds.filter((other) => other !== kind))
                }
              />
            ))}
          </fieldset>
        </fieldset>
        <div className="flex flex-wrap gap-3">
          {mayChange ? (
            <Button type="submit" size="lg">
              {t("saveSettings")}
            </Button>
          ) : null}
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
