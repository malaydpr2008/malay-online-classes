"use client";

import { useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Link, useRouter } from "@/i18n/navigation";
import {
  type AuthResult,
  authenticate2fa,
  confirmLoginCode,
  errorKey,
  isRateLimited,
  reauthenticate2fa,
  requestLoginCode,
  requestPasswordReset,
  resendVerification,
  resetPassword,
  safeNext,
  signIn,
  signUp,
  syncLocaleCookie,
  verifyEmail,
} from "@/lib/auth";
import { CodeField, ErrorSummary, Notice, PasswordField, TextField } from "./fields";
import { Checkbox } from "@/components/ui/choice";

type FieldErrors = Record<string, string>;

/** Split allauth errors into per-field messages and a summary list (all translated). */
function useErrorMapper() {
  const t = useTranslations("auth");
  return (result: AuthResult): { fields: FieldErrors; summary: string[] } => {
    if (isRateLimited(result)) return { fields: {}, summary: [t("errors.rate_limited")] };
    const fields: FieldErrors = {};
    const summary: string[] = [];
    for (const error of result.errors) {
      const message = t(errorKey(error) as "errors.generic");
      if (error.param && !fields[error.param]) fields[error.param] = message;
      summary.push(message);
    }
    if (!summary.length) summary.push(t("errors.generic"));
    return { fields, summary: [...new Set(summary)] };
  };
}

function finish(result: AuthResult, next: string) {
  if (result.user?.preferred_language) syncLocaleCookie(result.user.preferred_language);
  // full navigation so the header's account menu (and any server data) reflects the new session
  window.location.assign(next);
}

function useNext(fallback = "/") {
  const params = useSearchParams();
  return safeNext(params.get("next"), fallback);
}

function Submit({ pending, children }: { pending: boolean; children: ReactNode }) {
  const t = useTranslations("auth.common");
  return (
    <Button type="submit" size="lg" className="w-full" disabled={pending} aria-disabled={pending}>
      {pending ? t("working") : children}
    </Button>
  );
}

// ── Sign up ──────────────────────────────────────────────────────────────────────────────────

export function SignupForm() {
  const t = useTranslations("auth");
  const router = useRouter();
  const next = useNext();
  const mapErrors = useErrorMapper();
  const [pending, setPending] = useState(false);
  const [fields, setFields] = useState<FieldErrors>({});
  const [summary, setSummary] = useState<string[]>([]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const accept = form.get("accept_terms") === "on";
    if (!accept) {
      setFields({ accept_terms: t("errors.termsRequired") });
      setSummary([t("errors.termsRequired")]);
      return;
    }
    setPending(true);
    const email = String(form.get("email") ?? "").trim();
    const result = await signUp({
      email,
      // optional (slice 026g, Q4): without one the member signs in by an emailed code
      password: String(form.get("password") ?? "") || undefined,
      full_name: String(form.get("full_name") ?? "").trim(),
      accept_terms: true,
    });
    setPending(false);
    if (result.pendingFlow === "verify_email") {
      router.push({ pathname: "/auth/verify", query: { email, next } });
      return;
    }
    if (result.status === 200 && result.user) return finish(result, next);
    const mapped = mapErrors(result);
    setFields(mapped.fields);
    setSummary(mapped.summary);
  }

  return (
    <form onSubmit={onSubmit} noValidate={false} className="space-y-5">
      <ErrorSummary errors={summary} />
      <TextField
        label={t("signup.fullName")}
        name="full_name"
        autoComplete="name"
        required
        maxLength={150}
        error={fields.full_name}
      />
      <TextField
        label={t("signup.email")}
        name="email"
        type="email"
        autoComplete="email"
        required
        error={fields.email}
      />
      <PasswordField
        label={t("signup.password")}
        name="password"
        autoComplete="new-password"
        minLength={10}
        hint={t("signup.passwordHint")}
        error={fields.password}
      />
      <div className="space-y-1">
        <Checkbox
          name="accept_terms"
          required
          aria-invalid={fields.accept_terms ? true : undefined}
          className="py-0 text-sm"
          label={
            <span>
              {t.rich("signup.acceptTerms", {
                terms: (chunks) => (
                  <Link href="/legal/terms" className="font-semibold underline">
                    {chunks}
                  </Link>
                ),
                privacy: (chunks) => (
                  <Link href="/legal/privacy" className="font-semibold underline">
                    {chunks}
                  </Link>
                ),
              })}
            </span>
          }
        />
        {fields.accept_terms ? <p className="text-sm font-medium text-danger">{fields.accept_terms}</p> : null}
      </div>
      <Submit pending={pending}>{t("signup.submit")}</Submit>
      <p className="text-center text-sm text-muted">
        {t("signup.haveAccount")}{" "}
        <Link href={{ pathname: "/auth/login", query: { next } }} className="font-semibold text-text underline">
          {t("signup.signIn")}
        </Link>
      </p>
    </form>
  );
}

// ── Verify email ─────────────────────────────────────────────────────────────────────────────

const RESEND_SECONDS = 60;

export function VerifyForm() {
  const t = useTranslations("auth");
  const params = useSearchParams();
  const email = params.get("email");
  const next = useNext();
  const mapErrors = useErrorMapper();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string>();
  const [notice, setNotice] = useState<string>();
  const [wait, setWait] = useState(RESEND_SECONDS);

  useEffect(() => {
    if (wait <= 0) return;
    const timer = setTimeout(() => setWait((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code") ?? "").trim();
    if (!/^\d{6}$/.test(code)) return setError(t("errors.codeFormat"));
    setPending(true);
    const result = await verifyEmail(code);
    setPending(false);
    if (result.status === 200 && result.user) return finish(result, next);
    setError(mapErrors(result).summary[0]);
  }

  async function onResend() {
    setNotice(undefined);
    const result = await resendVerification();
    if (isRateLimited(result)) return setError(t("errors.rate_limited"));
    setError(undefined);
    setNotice(t("verify.resent"));
    setWait(RESEND_SECONDS);
  }

  return (
    <form onSubmit={onSubmit} className="space-y-5">
      <p className="text-muted">{email ? t("verify.body", { email }) : t("verify.bodyGeneric")}</p>
      {notice ? <Notice>{notice}</Notice> : null}
      <CodeField label={t("verify.code")} name="code" required error={error} />
      <Submit pending={pending}>{t("verify.submit")}</Submit>
      <div className="flex flex-col items-center gap-2 text-sm">
        {wait > 0 ? (
          <p className="text-muted" aria-live="polite">
            {t("verify.resendIn", { seconds: wait })}
          </p>
        ) : (
          <button type="button" onClick={onResend} className="min-h-11 font-semibold text-text underline">
            {t("verify.resend")}
          </button>
        )}
        <Link href={{ pathname: "/auth/signup", query: { next } }} className="min-h-11 text-muted underline">
          {t("verify.wrongEmail")}
        </Link>
      </div>
    </form>
  );
}

// ── Sign in (+ 2FA step) ─────────────────────────────────────────────────────────────────────

export function LoginForm() {
  const t = useTranslations("auth");
  const router = useRouter();
  const next = useNext();
  const mapErrors = useErrorMapper();
  // ?reauth=mfa: already signed in, but the admin needs a 2FA code in this session
  const search = useSearchParams();
  const reauthMfa = search.get("reauth") === "mfa";
  // ?step=mfa: a provider sign-in (Google) is waiting for this staff member's 2FA code (slice 026g)
  const pendingMfa = search.get("step") === "mfa";
  const [pending, setPending] = useState(false);
  const [step, setStep] = useState<"password" | "code" | "mfa">(reauthMfa || pendingMfa ? "mfa" : "password");
  const [summary, setSummary] = useState<string[]>([]);
  const [email, setEmail] = useState("");
  const codeRef = useRef<HTMLInputElement>(null);
  const emailRef = useRef<HTMLInputElement>(null);

  // move focus to the code field when the 2FA step appears (screen readers announce it)
  useEffect(() => {
    if (step === "mfa") codeRef.current?.focus();
  }, [step]);

  async function onPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const address = String(form.get("email") ?? "").trim();
    setEmail(address);
    setPending(true);
    const result = await signIn(address, String(form.get("password") ?? ""));
    setPending(false);
    if (result.status === 200 && result.user) return finish(result, next);
    if (result.pendingFlow === "mfa_authenticate") {
      setSummary([]);
      return setStep("mfa");
    }
    if (result.pendingFlow === "verify_email") {
      router.push({ pathname: "/auth/verify", query: { email: address, next } });
      return;
    }
    setSummary(mapErrors(result).summary);
  }

  // Sign in by an emailed code (slice 026g, Q4): the same next step whether or not the email has an
  // account (no enumeration); a staff member still passes 2FA after the code.
  async function onEmailCode() {
    const address = (emailRef.current?.value ?? "").trim();
    if (!address || !emailRef.current?.checkValidity()) {
      emailRef.current?.focus();
      return setSummary([t("login.emailNeeded")]);
    }
    setEmail(address);
    setPending(true);
    const result = await requestLoginCode(address);
    setPending(false);
    if (isRateLimited(result)) return setSummary([t("errors.rate_limited")]);
    if (result.status === 0) return setSummary([t("errors.network")]);
    setSummary([]);
    setStep("code");
  }

  async function onLoginCode(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code") ?? "").trim();
    if (!/^[A-Za-z0-9-]{4,12}$/.test(code)) return setSummary([t("errors.codeFormat")]);
    setPending(true);
    const result = await confirmLoginCode(code);
    setPending(false);
    if (result.status === 200 && result.user) return finish(result, next);
    if (result.pendingFlow === "mfa_authenticate") {
      setSummary([]);
      return setStep("mfa");
    }
    if (result.status === 409 || (result.status === 401 && !result.pendingFlow)) {
      // the code is used up or the attempt ended: start again from the email
      setSummary([t("errors.generic")]);
      return setStep("password");
    }
    setSummary(mapErrors(result).summary);
  }

  async function onCode(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code") ?? "").trim();
    setPending(true);
    const result = reauthMfa ? await reauthenticate2fa(code) : await authenticate2fa(code);
    setPending(false);
    if (result.status === 200 && result.user) return finish(result, next);
    if (reauthMfa && result.status === 401 && !result.user) {
      setSummary([]); // the session ended meanwhile: sign in from the start
      return setStep("password");
    }
    setSummary(mapErrors(result).summary);
  }

  if (step === "code") {
    return (
      <form onSubmit={onLoginCode} className="space-y-5" aria-labelledby="code-title">
        <h2 id="code-title" className="text-lg font-semibold text-text">
          {t("login.codeTitle")}
        </h2>
        <p className="text-muted">{t("login.codeBody", { email })}</p>
        <ErrorSummary errors={summary} />
        <CodeField label={t("login.code")} name="code" required />
        <Submit pending={pending}>{t("login.codeSubmit")}</Submit>
        <div className="flex flex-col items-center gap-2 text-sm">
          <p className="text-muted">
            {t("login.codeNew")}{" "}
            <Link href={{ pathname: "/auth/signup", query: { next } }} className="font-semibold text-text underline">
              {t("login.codeSignUp")}
            </Link>
          </p>
          <button
            type="button"
            onClick={() => {
              setSummary([]);
              setStep("password");
            }}
            className="min-h-11 text-muted underline"
          >
            {t("login.codeOtherEmail")}
          </button>
        </div>
      </form>
    );
  }

  if (step === "mfa") {
    return (
      <form onSubmit={onCode} className="space-y-5" aria-labelledby="mfa-title">
        <h2 id="mfa-title" className="text-lg font-semibold text-text">
          {t("login.twoFactorTitle")}
        </h2>
        <p className="text-muted">{t("login.twoFactorBody")}</p>
        <ErrorSummary errors={summary} />
        <TextField
          label={t("login.twoFactorCode")}
          name="code"
          autoComplete="one-time-code"
          inputMode="text"
          required
          ref={codeRef}
        />
        <Submit pending={pending}>{t("login.twoFactorSubmit")}</Submit>
      </form>
    );
  }

  return (
    <form onSubmit={onPassword} className="space-y-5">
      <ErrorSummary errors={summary} />
      <TextField
        label={t("login.email")}
        name="email"
        type="email"
        autoComplete="email"
        required
        defaultValue={email}
        ref={emailRef}
      />
      <PasswordField label={t("login.password")} name="password" autoComplete="current-password" required />
      <div className="flex justify-end">
        <Link
          href="/auth/reset"
          className="inline-flex min-h-11 items-center text-sm font-semibold text-text underline"
        >
          {t("login.forgot")}
        </Link>
      </div>
      <Submit pending={pending}>{t("login.submit")}</Submit>
      <Button
        type="button"
        variant="outline"
        size="lg"
        className="w-full"
        disabled={pending}
        aria-disabled={pending}
        onClick={onEmailCode}
      >
        {t("login.emailCode")}
      </Button>
      <p className="text-center text-sm text-muted">
        {t("login.noAccount")}{" "}
        <Link href={{ pathname: "/auth/signup", query: { next } }} className="font-semibold text-text underline">
          {t("login.signUp")}
        </Link>
      </p>
    </form>
  );
}

// ── Reset password (request code → code + new password) ────────────────────────────────────

export function ResetForm() {
  const t = useTranslations("auth");
  const next = useNext();
  const mapErrors = useErrorMapper();
  const [pending, setPending] = useState(false);
  const [step, setStep] = useState<"request" | "confirm">("request");
  const [summary, setSummary] = useState<string[]>([]);
  const [fields, setFields] = useState<FieldErrors>({});

  async function onRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = String(new FormData(event.currentTarget).get("email") ?? "").trim();
    setPending(true);
    const result = await requestPasswordReset(email);
    setPending(false);
    if (isRateLimited(result)) return setSummary([t("errors.rate_limited")]);
    if (result.status === 0) return setSummary([t("errors.network")]);
    // same next step whether or not the email exists (no account enumeration)
    setSummary([]);
    setStep("confirm");
  }

  async function onConfirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const code = String(form.get("code") ?? "").trim();
    if (!/^\d{6}$/.test(code)) return setFields({ key: t("errors.codeFormat") });
    setPending(true);
    const result = await resetPassword(code, String(form.get("password") ?? ""));
    setPending(false);
    if (result.status === 200 && result.user) return finish(result, next);
    const mapped = mapErrors(result);
    setFields(mapped.fields);
    setSummary(mapped.summary);
  }

  if (step === "confirm") {
    return (
      <form onSubmit={onConfirm} className="space-y-5" aria-labelledby="reset-confirm-title">
        <h2 id="reset-confirm-title" className="text-lg font-semibold text-text">
          {t("reset.sentTitle")}
        </h2>
        <p className="text-muted">{t("reset.sentBody")}</p>
        <ErrorSummary errors={summary} />
        <CodeField label={t("reset.code")} name="code" required error={fields.key} />
        <PasswordField
          label={t("reset.newPassword")}
          name="password"
          autoComplete="new-password"
          required
          minLength={10}
          hint={t("signup.passwordHint")}
          error={fields.password}
        />
        <Submit pending={pending}>{t("reset.confirmSubmit")}</Submit>
      </form>
    );
  }

  return (
    <form onSubmit={onRequest} className="space-y-5">
      <p className="text-muted">{t("reset.body")}</p>
      <ErrorSummary errors={summary} />
      <TextField label={t("reset.email")} name="email" type="email" autoComplete="email" required />
      <Submit pending={pending}>{t("reset.submit")}</Submit>
    </form>
  );
}
