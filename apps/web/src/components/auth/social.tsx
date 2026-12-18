"use client";

import { useLocale, useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { Button, buttonClasses } from "@/components/ui/button";
import { Link, useRouter } from "@/i18n/navigation";
import {
  type AuthResult,
  errorKey,
  getProviders,
  getSession,
  providerSignup,
  readCookie,
  safeNext,
  syncLocaleCookie,
} from "@/lib/auth";
import { ErrorSummary, TextField } from "./fields";
import { Checkbox } from "@/components/ui/choice";

const REDIRECT = "/_allauth/browser/v1/auth/provider/redirect";

/** "Continue with …" buttons for the providers the server has enabled (native form posts). */
export function SocialButtons() {
  const t = useTranslations("auth.common");
  const locale = useLocale();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const reauthMfa = params.get("reauth") === "mfa"; // only the code step is shown then
  const [providers, setProviders] = useState<{ id: string; name: string }[]>([]);
  const [csrf, setCsrf] = useState("");

  useEffect(() => {
    getProviders()
      .then((list) => {
        setProviders(list);
        setCsrf(readCookie("csrftoken") ?? "");
      })
      .catch(() => setProviders([]));
  }, []);

  if (!providers.length || reauthMfa) return null;
  const prefix = locale === "en" ? "" : `/${locale}`;
  const callback = `${prefix}/auth/callback?next=${encodeURIComponent(next)}`;

  return (
    <div className="space-y-3">
      {providers.map((provider) => (
        <form key={provider.id} method="post" action={REDIRECT}>
          <input type="hidden" name="provider" value={provider.id} />
          <input type="hidden" name="callback_url" value={callback} />
          <input type="hidden" name="process" value="login" />
          <input type="hidden" name="csrfmiddlewaretoken" value={csrf} />
          <button type="submit" className={buttonClasses({ variant: "outline", size: "lg", className: "w-full" })}>
            {t("continueWith", { provider: provider.name })}
          </button>
        </form>
      ))}
      <div className="flex items-center gap-3 text-sm text-muted" aria-hidden="true">
        <span className="h-px flex-1 bg-border" />
        {t("or")}
        <span className="h-px flex-1 bg-border" />
      </div>
    </div>
  );
}

/** Completes a social sign-in; asks for an email (+ name, terms) when the provider gave none. */
export function SocialCallback() {
  const t = useTranslations("auth");
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const failed = params.has("error");
  // allauth: "cancelled" = the visitor pressed Cancel at the provider; anything else failed between us and the
  // provider (e.g. a refused token exchange, home-cloud R21), which is not the visitor's doing.
  const cancelled = params.get("error") === "cancelled";
  const [state, setState] = useState<"checking" | "needEmail" | "error">(failed ? "error" : "checking");
  const [summary, setSummary] = useState<string[]>([]);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (failed) return;
    getSession().then((result) => {
      if (result.status === 200 && result.user) return finish(result, next);
      // staff with 2FA: the provider sign-in waits for the code (slice 026g, FR-007)
      if (result.pendingFlow === "mfa_authenticate") {
        router.replace({ pathname: "/auth/login", query: { next, step: "mfa" } });
        return;
      }
      setState(result.pendingFlow === "provider_signup" ? "needEmail" : "error");
    });
  }, [failed, next, router]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (form.get("accept_terms") !== "on") return setSummary([t("errors.termsRequired")]);
    const email = String(form.get("email") ?? "").trim();
    setPending(true);
    const result = await providerSignup({
      email,
      full_name: String(form.get("full_name") ?? "").trim(),
      accept_terms: true,
    });
    setPending(false);
    if (result.pendingFlow === "verify_email") {
      router.push({ pathname: "/auth/verify", query: { email, next } });
      return;
    }
    if (result.status === 200 && result.user) return finish(result, next);
    setSummary(result.errors.map((e) => t(errorKey(e) as "errors.generic")));
  }

  if (state === "checking") return <p role="status">{t("social.title")}</p>;

  if (state === "error") {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold text-text">{t("social.errorTitle")}</h2>
        <p className="text-muted">{t(cancelled ? "social.errorBodyCancelled" : "social.errorBodySite")}</p>
        <div className="flex flex-col gap-3 sm:flex-row">
          <Link href={{ pathname: "/auth/login", query: { next } }} className={buttonClasses({ variant: "primary" })}>
            {t("social.tryAgain")}
          </Link>
          <Link href={{ pathname: "/auth/login", query: { next } }} className={buttonClasses({ variant: "outline" })}>
            {t("social.useEmail")}
          </Link>
        </div>
      </div>
    );
  }

  return (
    <form onSubmit={onSubmit} className="space-y-5" aria-labelledby="need-email-title">
      <h2 id="need-email-title" className="text-lg font-semibold text-text">
        {t("social.needEmailTitle")}
      </h2>
      <p className="text-muted">{t("social.needEmailBody")}</p>
      <ErrorSummary errors={summary} />
      <TextField label={t("signup.fullName")} name="full_name" autoComplete="name" required maxLength={150} />
      <TextField label={t("signup.email")} name="email" type="email" autoComplete="email" required />
      <Checkbox
        name="accept_terms"
        required
        className="py-0 text-sm"
        label={
          <span>
            {t.rich("signup.acceptTerms", {
              terms: (c) => (
                <Link href="/legal/terms" className="font-semibold underline">
                  {c}
                </Link>
              ),
              privacy: (c) => (
                <Link href="/legal/privacy" className="font-semibold underline">
                  {c}
                </Link>
              ),
            })}
          </span>
        }
      />
      <Button type="submit" size="lg" className="w-full" disabled={pending}>
        {t("social.continue")}
      </Button>
    </form>
  );
}

/** Shown on /auth/error (allauth's socialaccount_login_error redirect). */
export function SocialError() {
  const t = useTranslations("auth");
  const next = safeNext(useSearchParams().get("next"));
  return (
    <div className="space-y-4">
      <p className="text-muted">{t("social.errorBody")}</p>
      <div className="flex flex-col gap-3 sm:flex-row">
        <Link href={{ pathname: "/auth/login", query: { next } }} className={buttonClasses({ variant: "primary" })}>
          {t("social.tryAgain")}
        </Link>
        <Link href={{ pathname: "/auth/login", query: { next } }} className={buttonClasses({ variant: "outline" })}>
          {t("social.useEmail")}
        </Link>
      </div>
    </div>
  );
}

function finish(result: AuthResult, next: string) {
  if (result.user?.preferred_language) syncLocaleCookie(result.user.preferred_language);
  window.location.assign(next);
}
