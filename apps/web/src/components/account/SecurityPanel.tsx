"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { ErrorSummary, Notice, PasswordField } from "@/components/auth/fields";
import { Button } from "@/components/ui/button";
import { changePassword, type ConnectedAccount, disconnectProvider, errorKey, listProviderAccounts } from "@/lib/auth";
import { getMe } from "@/lib/me";
import { useMe } from "./AccountShell";

export function PasswordSection() {
  const t = useTranslations();
  const { me, setMe } = useMe();
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<string>();
  const [summary, setSummary] = useState<string[]>([]);
  const hasPassword = me.has_usable_password;

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formEl = event.currentTarget;
    const form = new FormData(formEl);
    setPending(true);
    const result = await changePassword(
      String(form.get("new_password") ?? ""),
      hasPassword ? String(form.get("current_password") ?? "") : undefined,
    );
    setPending(false);
    if (result.status === 200) {
      setSummary([]);
      setNotice(t("me.security.passwordChanged"));
      formEl.reset();
      const fresh = await getMe();
      if (fresh) setMe(fresh);
      return;
    }
    setSummary(result.errors.map((e) => t(`auth.${errorKey(e)}` as "auth.errors.generic")));
  }

  return (
    <section aria-labelledby="password-title" className="max-w-xl space-y-4">
      <h2 id="password-title" className="text-xl font-semibold text-text">
        {t("me.security.passwordTitle")}
      </h2>
      {!hasPassword ? <p className="text-muted">{t("me.security.setPasswordBody")}</p> : null}
      {notice ? <Notice>{notice}</Notice> : null}
      <form onSubmit={onSubmit} className="space-y-5">
        <ErrorSummary errors={summary} />
        {hasPassword ? (
          <PasswordField
            label={t("me.security.currentPassword")}
            name="current_password"
            autoComplete="current-password"
            required
          />
        ) : null}
        <PasswordField
          label={t("me.security.newPassword")}
          name="new_password"
          autoComplete="new-password"
          required
          minLength={10}
          hint={t("auth.signup.passwordHint")}
        />
        <Button type="submit" disabled={pending}>
          {hasPassword ? t("me.security.changePassword") : t("me.security.setPassword")}
        </Button>
      </form>
    </section>
  );
}

export function ConnectedAccounts() {
  const t = useTranslations("me.security");
  const { me } = useMe();
  const [accounts, setAccounts] = useState<ConnectedAccount[] | null>(null);
  const [message, setMessage] = useState<string>();

  const load = useCallback(() => listProviderAccounts().then(setAccounts), []);
  useEffect(() => {
    void load();
  }, [load]);

  // the last sign-in method can't be removed (FR-010): no password + one social account
  const isLast = !me.has_usable_password && (accounts?.length ?? 0) <= 1;

  async function onDisconnect(account: ConnectedAccount) {
    if (isLast) return setMessage(t("lastMethod"));
    const result = await disconnectProvider(account.provider.id, account.uid);
    setMessage(result.status === 200 ? t("disconnected") : t("lastMethod"));
    await load();
  }

  return (
    <section aria-labelledby="providers-title" className="max-w-xl space-y-4">
      <h2 id="providers-title" className="text-xl font-semibold text-text">
        {t("providersTitle")}
      </h2>
      {message ? <p role="status">{message}</p> : null}
      {accounts && accounts.length === 0 ? <p className="text-muted">{t("providersEmpty")}</p> : null}
      <ul className="divide-y divide-border rounded-lg border border-border">
        {(accounts ?? []).map((account) => (
          <li key={`${account.provider.id}-${account.uid}`} className="flex items-center justify-between gap-3 p-4">
            <span>
              <span className="font-semibold text-text">{account.provider.name}</span>
              <span className="block text-sm text-muted">{account.display}</span>
            </span>
            <Button variant="outline" size="sm" className="min-h-11" onClick={() => onDisconnect(account)}>
              {t("disconnect")}
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}
