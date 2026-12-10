"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { ErrorSummary } from "@/components/auth/fields";
import { Button, buttonClasses } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";
import { type ConsentRecord, type DataExport, getExport, listConsents, requestDeletion, requestExport } from "@/lib/me";
import { useMe } from "./AccountShell";
import { ReauthForm } from "./Reauth";
import { Checkbox } from "@/components/ui/choice";

export function ConsentHistory() {
  const t = useTranslations();
  const format = useFormatter();
  const [records, setRecords] = useState<ConsentRecord[] | null>(null);

  useEffect(() => {
    void listConsents().then(setRecords);
  }, []);

  function consentLine(r: ConsentRecord) {
    const date = format.dateTime(new Date(r.granted_at), { dateStyle: "medium", timeStyle: "short" });
    const source = t(`me.privacy.source.${r.source}`);
    if (r.purpose === "telegram_updates") return t(`me.privacy.telegramLine.${r.action}`, { date, source });
    return t("me.privacy.consentLine", { date, terms: r.terms_version, privacy: r.privacy_version, source });
  }

  return (
    <section aria-labelledby="consents-title" className="max-w-xl space-y-4">
      <h2 id="consents-title" className="text-xl font-semibold text-text">
        {t("me.privacy.consentsTitle")}
      </h2>
      <p className="text-muted">{t("me.privacy.consentsBody")}</p>
      {records && records.length === 0 ? <p className="text-muted">{t("me.privacy.consentsEmpty")}</p> : null}
      <ul className="space-y-2">
        {(records ?? []).map((r) => (
          <li key={r.granted_at} className="rounded-md border border-border px-4 py-3 text-sm text-text">
            {consentLine(r)}
          </li>
        ))}
      </ul>
      <p className="flex flex-wrap gap-x-4 text-sm">
        <Link href="/legal/terms" className="font-semibold text-text underline">
          {t("common.terms")}
        </Link>
        <Link href="/legal/privacy" className="font-semibold text-text underline">
          {t("common.privacy")}
        </Link>
      </p>
    </section>
  );
}

const POLL_MS = 1500;
const POLL_LIMIT = 40; // ~1 minute

export function DataExportSection() {
  const t = useTranslations("me.privacy");
  const format = useFormatter();
  const [state, setState] = useState<"idle" | "preparing" | "ready" | "limit" | "failed">("idle");
  const [ready, setReady] = useState<DataExport | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  useEffect(() => () => clearTimeout(timer.current), []);

  function poll(id: string, attempt = 0) {
    timer.current = setTimeout(async () => {
      const current = await getExport(id);
      if (current?.status === "ready" && current.download_url) {
        setReady(current);
        return setState("ready");
      }
      if (current?.status === "failed" || attempt >= POLL_LIMIT) return setState("failed");
      poll(id, attempt + 1);
    }, POLL_MS);
  }

  async function onStart() {
    setState("preparing");
    const { export: created, status } = await requestExport();
    if (status === 429) return setState("limit");
    if (!created) return setState("failed");
    poll(created.id);
  }

  return (
    <section aria-labelledby="export-title" className="max-w-xl space-y-4">
      <h2 id="export-title" className="text-xl font-semibold text-text">
        {t("exportTitle")}
      </h2>
      <p className="text-muted">{t("exportBody")}</p>
      <div role="status" className="text-sm text-text empty:hidden">
        {state === "preparing" ? t("exportPreparing") : null}
        {state === "ready" ? t("exportReady") : null}
      </div>
      {state === "limit" ? <ErrorSummary errors={[t("exportLimit")]} /> : null}
      {state === "failed" ? <ErrorSummary errors={[t("exportFailed")]} /> : null}
      {state === "ready" && ready?.download_url ? (
        <div className="space-y-2">
          <a href={ready.download_url} download className={buttonClasses({ variant: "primary" })}>
            {t("exportDownload")}
          </a>
          {ready.expires_at ? (
            <p className="text-sm text-muted">
              {t("exportValidUntil", {
                time: format.dateTime(new Date(ready.expires_at), { dateStyle: "medium", timeStyle: "short" }),
              })}
            </p>
          ) : null}
        </div>
      ) : (
        <Button onClick={onStart} disabled={state === "preparing"}>
          {t("exportStart")}
        </Button>
      )}
    </section>
  );
}

export function DeleteAccountSection() {
  const t = useTranslations();
  const format = useFormatter();
  const { me } = useMe();
  const [open, setOpen] = useState(false);
  const [understood, setUnderstood] = useState(false);
  const [pending, setPending] = useState(false);
  const [needsReauth, setNeedsReauth] = useState(false);
  const [scheduledFor, setScheduledFor] = useState<string>();
  const [summary, setSummary] = useState<string[]>([]);

  async function onDelete() {
    setPending(true);
    const result = await requestDeletion();
    setPending(false);
    if (result.status === 202 && result.scheduledFor) return setScheduledFor(result.scheduledFor);
    if (result.status === 403 && result.code === "reauthentication_required") return setNeedsReauth(true);
    if (result.status === 409) return setSummary([t("me.privacy.deleteStaff")]);
    setSummary([t("auth.errors.generic")]);
  }

  if (scheduledFor) {
    return (
      <section aria-labelledby="delete-title" className="max-w-xl space-y-4">
        <h2 id="delete-title" className="text-xl font-semibold text-text">
          {t("me.privacy.deleteTitle")}
        </h2>
        <p role="status" className="rounded-md border border-border bg-surface-2 px-4 py-3 text-text">
          {t("me.privacy.deleted", { date: format.dateTime(new Date(scheduledFor), { dateStyle: "long" }) })}
        </p>
        {/* full navigation: the header's account menu must see that the session has ended */}
        {/* eslint-disable-next-line @next/next/no-location-assign-relative-destination */}
        <Button variant="outline" onClick={() => window.location.assign("/")}>
          {t("me.privacy.home")}
        </Button>
      </section>
    );
  }

  return (
    <section aria-labelledby="delete-title" className="max-w-xl space-y-4">
      <h2 id="delete-title" className="text-xl font-semibold text-text">
        {t("me.privacy.deleteTitle")}
      </h2>
      <p className="text-muted">{t("me.privacy.deleteBody")}</p>
      <ErrorSummary errors={summary} />
      {me.is_staff ? (
        <p className="text-sm font-semibold text-text">{t("me.privacy.deleteStaff")}</p>
      ) : !open ? (
        <Button variant="outline" onClick={() => setOpen(true)}>
          {t("me.privacy.deleteStart")}
        </Button>
      ) : (
        <div className="space-y-4 rounded-lg border border-danger/40 bg-danger-soft/40 p-4">
          <Checkbox
            checked={understood}
            onChange={(e) => setUnderstood(e.target.checked)}
            label={t("me.privacy.deleteUnderstand")}
          />
          {needsReauth ? (
            <ReauthForm
              onCancel={() => setNeedsReauth(false)}
              onDone={() => {
                setNeedsReauth(false);
                void onDelete();
              }}
            />
          ) : (
            <div className="flex flex-wrap gap-3">
              <Button
                variant="outline"
                className="border-danger font-semibold text-danger"
                disabled={!understood || pending}
                onClick={() => void onDelete()}
              >
                {t("me.privacy.deleteConfirm")}
              </Button>
              <Button variant="outline" onClick={() => setOpen(false)}>
                {t("me.security.cancel")}
              </Button>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
