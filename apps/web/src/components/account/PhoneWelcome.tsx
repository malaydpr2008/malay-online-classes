"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useState } from "react";
import { ErrorSummary, Notice, TextField } from "@/components/auth/fields";
import { Button } from "@/components/ui/button";
import { safeNext } from "@/lib/auth";
import { laterPhone, updateMe } from "@/lib/me";
import { useMe } from "./AccountShell";

/**
 * `/me/welcome` (slice 019 US1): one field, the phone, with Save and Later. Reached from the phone card, which
 * passes the page being read as `next`; both buttons return there with a full page load, so the next page's
 * session no longer asks (`ask_phone`). Later is final (FR-006). The backend turns Indian-style numbers into
 * E.164 (research R3); the form only reports what it refuses.
 */
export function PhoneWelcome() {
  const t = useTranslations("me");
  const locale = useLocale();
  const { me, setMe } = useMe();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string>();
  const [notice, setNotice] = useState<string>();

  function back() {
    const fallback = locale === "en" ? "/me" : `/${locale}/me`;
    window.location.assign(safeNext(new URLSearchParams(window.location.search).get("next"), fallback));
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const phone = String(new FormData(event.currentTarget).get("phone") ?? "").trim();
    if (!phone) return setError(t("errors.phone"));
    setPending(true);
    setError(undefined);
    const result = await updateMe({ phone });
    if (result.me) {
      setMe(result.me);
      setNotice(t("welcome.saved"));
      return back();
    }
    setPending(false);
    setError(result.errors?.phone ? t("errors.phone") : t("errors.generic"));
  }

  async function onLater() {
    setPending(true);
    await laterPhone();
    back();
  }

  return (
    <div className="max-w-xl space-y-6">
      {notice ? <Notice>{notice}</Notice> : null}
      <ErrorSummary errors={error ? [error] : []} />
      <div className="space-y-2">
        <h2 className="text-xl font-semibold text-text">{t("welcome.title")}</h2>
        <p className="text-muted">{t("welcome.intro")}</p>
      </div>
      <form onSubmit={onSubmit} className="space-y-5" aria-label={t("welcome.title")} noValidate>
        <TextField
          label={t("welcome.phone")}
          name="phone"
          type="tel"
          autoComplete="tel"
          inputMode="tel"
          required
          defaultValue={me.phone}
          hint={t("profile.phoneHint")}
          error={error}
        />
        <div className="flex flex-wrap gap-3">
          <Button type="submit" size="lg" disabled={pending}>
            {t("welcome.save")}
          </Button>
          {me.phone ? null : (
            <Button variant="ghost" size="lg" disabled={pending} onClick={onLater} data-later>
              {t("welcome.later")}
            </Button>
          )}
        </div>
      </form>
    </div>
  );
}
