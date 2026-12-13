"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";
import { Link } from "@/i18n/navigation";
import {
  cancelDocument,
  type DocumentKind,
  documentFile,
  documentPdfAddress,
  getDocument,
  type IssuedDocument,
  type PaymentWay,
} from "@/lib/setu";
import { useInstitute } from "./InstituteShell";
import { Loading, Part, Said, useChange, useDay } from "./parts";

/** `/institute/work/{slug}/documents/{id}`: one paper, to download, send or cancel (026 US1, US2). */
export function DocumentPage({ id, made }: { id: number; made: boolean }) {
  const t = useTranslations("setu.documents");
  const day = useDay();
  const { institute, reload, isHead, mayChange } = useInstitute();
  const slug = institute.slug;
  const [found, setFound] = useState<IssuedDocument | "gone" | null>(null);
  const [cancelling, setCancelling] = useState(false);
  // Only phones and some browsers can hand a file to WhatsApp; the button is drawn after loading, so no mismatch
  const [canShare] = useState(() => {
    if (typeof navigator === "undefined" || typeof navigator.canShare !== "function") return false;
    return navigator.canShare({ files: [new File([""], "x.pdf", { type: "application/pdf" })] });
  });
  const [sharing, setSharing] = useState(false);

  const load = useCallback(() => getDocument(slug, id).then(({ data }) => setFound(data ?? "gone")), [slug, id]);
  const { run, ...said } = useChange(reload, load);

  useEffect(() => {
    void load();
  }, [load]);

  const back = (
    <Link
      href={`/institute/work/${slug}/documents`}
      prefetch={false}
      className={buttonClasses({ variant: "outline", size: "lg" })}
    >
      {t("back")}
    </Link>
  );
  if (found === null) return <Loading />;
  if (found === "gone") {
    return (
      <Part title={t("title")}>
        <Alert variant="warning">{t("gone")}</Alert>
        {back}
      </Part>
    );
  }

  const values = found.values as Record<string, unknown>;
  const text = (name: string) => (typeof values[name] === "string" ? (values[name] as string) : "");
  const kind = found.kind as DocumentKind;

  async function share() {
    setSharing(true);
    const file = await documentFile(slug, id);
    setSharing(false);
    if (file) await navigator.share({ files: [file], title: file.name }).catch(() => undefined);
  }

  async function cancel(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const reason = String(new FormData(event.currentTarget).get("reason") ?? "").trim();
    const answer = await run(() => cancelDocument(slug, id, reason), t("cancelledNow"));
    if (answer.data) setCancelling(false);
  }

  const facts: [string, string][] = [
    [t("number"), found.number],
    [t("date"), day(found.date)],
    ...(kind === "receipt"
      ? ([
          [t("receivedFrom"), text("received_from")],
          [t("purpose"), text("purpose")],
          [t("rupees"), text("figures")],
          [t("inWords"), text("words")],
          [t("way"), t(`ways.${text("way") as PaymentWay}`) + (text("reference") ? ` · ${text("reference")}` : "")],
        ] as [string, string][])
      : []),
    ...(text("student_name")
      ? ([[t("student"), `${text("student_name")} · ${text("student_number")}`]] as [string, string][])
      : []),
    [t("checkCode"), found.code],
    [t("madeBy"), `${found.made_by ?? t("former")} · ${day(found.made_at, true)}`],
  ];
  return (
    <Part title={`${t(`kinds.${kind}`)} ${found.number}`}>
      <Said {...said} />
      {made && !found.cancelled ? <Alert variant="success">{t("madeNow")}</Alert> : null}
      {found.cancelled ? (
        <Alert variant="warning">
          {t("cancelledBy", {
            name: found.cancelled_by ?? t("former"),
            date: found.cancelled_at ? day(found.cancelled_at) : "",
            reason: found.reason,
          })}
        </Alert>
      ) : null}
      <dl
        className={cardClasses({ className: "grid max-w-2xl gap-4 p-5 sm:grid-cols-2 sm:p-6" })}
        data-testid="setu-document"
      >
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="font-semibold break-words text-text">{value}</dd>
          </div>
        ))}
        {found.cancelled ? (
          <div>
            <Badge variant="danger">{t("cancelled")}</Badge>
          </div>
        ) : null}
      </dl>
      <div className="flex flex-wrap gap-3">
        <a href={documentPdfAddress(slug, id)} className={buttonClasses({ variant: "primary", size: "lg" })}>
          {t("downloadPdf")}
        </a>
        {canShare ? (
          <Button size="lg" variant="outline" loading={sharing} onClick={() => void share()}>
            {t("share")}
          </Button>
        ) : null}
        {isHead && mayChange && !found.cancelled ? (
          <Button size="lg" variant="ghost" aria-expanded={cancelling} onClick={() => setCancelling(!cancelling)}>
            {t("cancel")}
          </Button>
        ) : null}
        {back}
      </div>
      <p className="max-w-prose text-sm text-muted">{t("shareHint")}</p>
      {cancelling ? (
        <form
          onSubmit={cancel}
          noValidate
          className={cardClasses({ variant: "outlined", className: "max-w-xl space-y-4 p-5" })}
          aria-label={t("cancel")}
        >
          <p className="text-text">{t("cancelSure")}</p>
          <TextField label={t("cancelReason")} name="reason" maxLength={200} required />
          <div className="flex flex-wrap gap-3">
            <Button type="submit" variant="danger">
              {t("cancelYes")}
            </Button>
            <Button variant="outline" onClick={() => setCancelling(false)}>
              {t("keep")}
            </Button>
          </div>
        </form>
      ) : null}
    </Part>
  );
}
