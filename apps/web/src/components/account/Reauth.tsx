"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { ErrorSummary, PasswordField, TextField } from "@/components/auth/fields";
import { Button } from "@/components/ui/button";
import { type AuthResult, errorKey, isRateLimited, reauthenticate, reauthenticate2fa } from "@/lib/auth";
import { useMe } from "./AccountShell";

/** "Confirm it's you": password, or an authenticator code for accounts without a password. */
export function ReauthForm({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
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

export function messagesFor(result: AuthResult, t: Translate): string[] {
  if (isRateLimited(result)) return [t("auth.errors.rate_limited")];
  const list = result.errors.map((e) => t(`auth.${errorKey(e)}` as "auth.errors.generic"));
  return list.length ? [...new Set(list)] : [t("auth.errors.generic")];
}
