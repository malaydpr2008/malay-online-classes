"use client";

import { useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { CodeField, ErrorSummary, Notice, PasswordField, TextField } from "@/components/auth/fields";
import { Button, buttonClasses } from "@/components/ui/button";
import {
  activateTotp,
  type AuthResult,
  deactivateTotp,
  errorKey,
  getRecoveryCodes,
  getTwoFactorStatus,
  isRateLimited,
  needsReauth,
  reauthenticate,
  reauthenticate2fa,
  regenerateRecoveryCodes,
  safeNext,
  startTotpSetup,
  type TwoFactorStatus,
} from "@/lib/auth";
import { useMe } from "./AccountShell";

/** otpauth:// URL as an inline SVG QR code; the encoder is only downloaded when setup starts. */
function QrCode({ value, label }: { value: string; label: string }) {
  const [qr, setQr] = useState<{ size: number; path: string } | null>(null);

  useEffect(() => {
    let alive = true;
    void import("uqr").then(({ encode }) => {
      const { data, size } = encode(value, { ecc: "M", border: 2 });
      let path = "";
      data.forEach((row, y) => row.forEach((dark, x) => dark && (path += `M${x} ${y}h1v1h-1z`)));
      if (alive) setQr({ size, path });
    });
    return () => {
      alive = false;
    };
  }, [value]);

  return (
    <div className="size-52 rounded-lg border border-border bg-white p-2">
      {qr ? (
        <svg role="img" aria-label={label} viewBox={`0 0 ${qr.size} ${qr.size}`} shapeRendering="crispEdges">
          <path d={qr.path} fill="#000" />
        </svg>
      ) : null}
    </div>
  );
}

/** "Confirm it's you": password, or an authenticator code for accounts without a password. */
function ReauthForm({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
  const t = useTranslations();
  const { me } = useMe();
  const byPassword = me.has_usable_password;
  const [pending, setPending] = useState(false);
  const [summary, setSummary] = useState<string[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => inputRef.current?.focus(), []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = String(new FormData(event.currentTarget).get("secret") ?? "").trim();
    setPending(true);
    const result = byPassword ? await reauthenticate(value) : await reauthenticate2fa(value);
    setPending(false);
    if (result.status === 200) return onDone();
    setSummary(messagesFor(result, t));
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4 rounded-lg border border-border p-4" aria-labelledby="reauth-title">
      <h3 id="reauth-title" className="font-semibold text-text">
        {t("me.security.confirmTitle")}
      </h3>
      <p className="text-sm text-muted">
        {byPassword ? t("me.security.confirmPasswordBody") : t("me.security.confirmCodeBody")}
      </p>
      <ErrorSummary errors={summary} />
      {byPassword ? (
        <PasswordField
          label={t("me.security.currentPassword")}
          name="secret"
          autoComplete="current-password"
          required
          ref={inputRef}
        />
      ) : (
        <TextField
          label={t("auth.login.twoFactorCode")}
          name="secret"
          autoComplete="one-time-code"
          required
          ref={inputRef}
        />
      )}
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={pending}>
          {t("me.security.confirm")}
        </Button>
        <Button type="button" variant="outline" onClick={onCancel}>
          {t("me.security.cancel")}
        </Button>
      </div>
    </form>
  );
}

type Translate = ReturnType<typeof useTranslations>;

function messagesFor(result: AuthResult, t: Translate): string[] {
  if (isRateLimited(result)) return [t("auth.errors.rate_limited")];
  const list = result.errors.map((e) => t(`auth.${errorKey(e)}` as "auth.errors.generic"));
  return list.length ? [...new Set(list)] : [t("auth.errors.generic")];
}

function RecoveryCodes({ codes, onDone }: { codes: string[]; onDone: () => void }) {
  const t = useTranslations("me.security");
  const [copied, setCopied] = useState(false);
  const text = codes.join("\n");

  function download() {
    const url = URL.createObjectURL(new Blob([`${text}\n`], { type: "text/plain" }));
    const a = Object.assign(document.createElement("a"), {
      href: url,
      download: "malay-online-classes-recovery-codes.txt",
    });
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-4 rounded-lg border border-border p-4">
      <h3 className="font-semibold text-text">{t("codesTitle")}</h3>
      <p className="text-sm text-muted">{t("codesBody")}</p>
      <ol aria-label={t("codesTitle")} className="grid grid-cols-2 gap-2 font-mono text-base sm:grid-cols-3">
        {codes.map((code) => (
          <li key={code} className="rounded-md bg-surface-2 px-3 py-2 text-center text-text">
            {code}
          </li>
        ))}
      </ol>
      <div className="flex flex-wrap gap-3">
        <Button variant="outline" onClick={() => navigator.clipboard.writeText(text).then(() => setCopied(true))}>
          {t("copyCodes")}
        </Button>
        <Button variant="outline" onClick={download}>
          {t("downloadCodes")}
        </Button>
        <Button onClick={onDone}>{t("codesSaved")}</Button>
      </div>
      {copied ? (
        <p role="status" className="text-sm text-muted">
          {t("copied")}
        </p>
      ) : null}
    </div>
  );
}

export function TwoFactorSection() {
  const t = useTranslations();
  const { me } = useMe();
  const params = useSearchParams();
  const required = params.get("setup") === "2fa";
  const next = safeNext(params.get("next"), "/admin/");

  const [status, setStatus] = useState<TwoFactorStatus | null>(null);
  const [view, setView] = useState<"idle" | "setup" | "codes">("idle");
  const [setup, setSetup] = useState<{ secret: string; url: string } | null>(null);
  const [codes, setCodes] = useState<string[]>([]);
  const [notice, setNotice] = useState<string>();
  const [summary, setSummary] = useState<string[]>([]);
  const [pending, setPending] = useState(false);
  const [keyCopied, setKeyCopied] = useState(false);
  // an action waiting for "confirm it's you"; re-run once confirmed
  const [retry, setRetry] = useState<(() => Promise<void>) | null>(null);

  const load = useCallback(() => getTwoFactorStatus().then(setStatus), []);
  useEffect(() => {
    void load();
  }, [load]);

  /** Runs an allauth call; asks for reauthentication first if the server wants it. */
  async function run(action: () => Promise<AuthResult>, onOk: (result: AuthResult) => Promise<void> | void) {
    setPending(true);
    const result = await action();
    setPending(false);
    if (needsReauth(result)) {
      setRetry(() => () => run(action, onOk));
      return;
    }
    if (result.status === 200) {
      setSummary([]);
      await onOk(result);
      return;
    }
    setSummary(messagesFor(result, t));
  }

  async function showCodes() {
    const { codes: fresh } = await getRecoveryCodes();
    setCodes(fresh ?? []);
    setView("codes");
  }

  async function onStart() {
    setNotice(undefined);
    const fresh = await startTotpSetup();
    if (!fresh) return setSummary([t("auth.errors.generic")]);
    setSetup(fresh);
    setView("setup");
  }

  function onVerify(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code") ?? "").trim();
    void run(
      () => activateTotp(code),
      async () => {
        setNotice(t("me.security.enabled"));
        setSetup(null);
        await load();
        await showCodes();
      },
    );
  }

  if (!status) return null;

  return (
    <section aria-labelledby="twofactor-title" className="max-w-xl space-y-4">
      <h2 id="twofactor-title" className="text-xl font-semibold text-text">
        {t("me.security.twoFactorTitle")}
      </h2>
      {required && !status.totp ? (
        <p
          role="alert"
          className="rounded-md border border-accent/50 bg-accent/10 px-4 py-3 text-sm font-semibold text-text"
        >
          {t("me.security.requiredBanner")}
        </p>
      ) : null}
      {notice ? <Notice>{notice}</Notice> : null}
      <ErrorSummary errors={summary} />

      {retry ? (
        <ReauthForm
          onCancel={() => setRetry(null)}
          onDone={() => {
            const action = retry;
            setRetry(null);
            void action();
          }}
        />
      ) : null}

      {view === "codes" ? (
        <RecoveryCodes codes={codes} onDone={() => setView("idle")} />
      ) : view === "setup" && setup ? (
        <form onSubmit={onVerify} className="space-y-4">
          <p className="text-text">{t("me.security.scan")}</p>
          <QrCode value={setup.url} label={t("me.security.qrAlt")} />
          <p className="text-sm text-muted">{t("me.security.manualKey")}</p>
          <div className="flex flex-wrap items-center gap-3">
            <code
              data-testid="totp-secret"
              className="rounded-md bg-surface-2 px-3 py-2 font-mono text-sm break-all text-text"
            >
              {setup.secret}
            </code>
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="min-h-11"
              onClick={() => navigator.clipboard.writeText(setup.secret).then(() => setKeyCopied(true))}
            >
              {keyCopied ? t("me.security.copied") : t("me.security.copyKey")}
            </Button>
          </div>
          <p className="text-text">{t("me.security.enterCode")}</p>
          <CodeField label={t("me.security.code")} name="code" required />
          <div className="flex flex-wrap gap-3">
            <Button type="submit" disabled={pending}>
              {t("me.security.verify")}
            </Button>
            <Button type="button" variant="outline" onClick={() => setView("idle")}>
              {t("me.security.cancel")}
            </Button>
          </div>
        </form>
      ) : status.totp ? (
        <div className="space-y-4">
          <p className="font-semibold text-text">{t("me.security.twoFactorOn")}</p>
          {status.recoveryUnused !== null ? (
            <p className="text-sm text-muted">{t("me.security.codesLeft", { count: status.recoveryUnused })}</p>
          ) : null}
          {me.is_staff ? <p className="text-sm text-muted">{t("me.security.staffRequired")}</p> : null}
          <div className="flex flex-wrap gap-3">
            <Button
              variant="outline"
              disabled={pending}
              onClick={() => run(regenerateRecoveryCodes, async () => (await load(), showCodes()))}
            >
              {t("me.security.newCodes")}
            </Button>
            {!me.is_staff ? (
              <Button
                variant="outline"
                disabled={pending}
                onClick={() =>
                  run(deactivateTotp, async () => {
                    setNotice(t("me.security.turnedOff"));
                    await load();
                  })
                }
              >
                {t("me.security.turnOff")}
              </Button>
            ) : null}
          </div>
          {required && me.is_staff ? (
            <a href={next} className={buttonClasses({ variant: "primary" })}>
              {t("me.security.continueAdmin")}
            </a>
          ) : null}
        </div>
      ) : (
        <div className="space-y-4">
          <p className="text-muted">{t("me.security.twoFactorIntro")}</p>
          <p className="text-sm text-muted">{t("me.security.twoFactorOff")}</p>
          <Button onClick={onStart}>{t("me.security.setUp")}</Button>
        </div>
      )}
    </section>
  );
}
