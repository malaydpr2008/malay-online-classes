"use client";

import { useLocale, useTranslations } from "next-intl";
import { type ChangeEvent, type FormEvent, useRef, useState } from "react";
import { ErrorSummary, Notice, TextField } from "@/components/auth/fields";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import type { Locale } from "@/i18n/routing";
import { syncLocaleCookie } from "@/lib/auth";
import { deleteAvatar, updateMe, uploadAvatar } from "@/lib/me";
import { useMe } from "./AccountShell";
import { Label } from "@/components/ui/field";
import { Select } from "@/components/ui/input";

const MAX_AVATAR_BYTES = 2 * 1024 * 1024;

export function ProfileForm() {
  const t = useTranslations("me");
  const { me, setMe } = useMe();
  const locale = useLocale();
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<string>();
  const [errors, setErrors] = useState<Record<string, string>>({});
  const fileRef = useRef<HTMLInputElement>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const language = String(form.get("preferred_language")) as Locale;
    setPending(true);
    setNotice(undefined);
    const result = await updateMe({
      full_name: String(form.get("full_name") ?? "").trim(),
      phone: String(form.get("phone") ?? "").trim(),
      preferred_language: language,
    });
    setPending(false);
    if (result.me) {
      setMe(result.me);
      setErrors({});
      syncLocaleCookie(language);
      if (language !== locale) {
        // switch the whole site to the newly preferred language (keeps the remembered language
        // and the page language consistent)
        window.location.assign(language === "en" ? "/me" : `/${language}/me`);
        return;
      }
      return setNotice(t("profile.saved"));
    }
    const fieldErrors = result.errors ?? {};
    setErrors({
      ...(fieldErrors.full_name ? { full_name: t("errors.fullName") } : {}),
      ...(fieldErrors.phone ? { phone: t("errors.phone") } : {}),
      ...(fieldErrors.preferred_language ? { preferred_language: t("errors.generic") } : {}),
      ...(!fieldErrors.full_name && !fieldErrors.phone ? { form: t("errors.generic") } : {}),
    });
  }

  async function onFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setNotice(undefined);
    if (file.size > MAX_AVATAR_BYTES) return setErrors({ avatar: t("errors.fileTooLarge") });
    const result = await uploadAvatar(file);
    if (result.me) {
      setMe(result.me);
      setErrors({});
      return setNotice(t("profile.uploaded"));
    }
    setErrors({ avatar: result.status === 413 ? t("errors.fileTooLarge") : t("errors.fileInvalid") });
  }

  async function onRemove() {
    if (await deleteAvatar()) {
      setMe({ ...me, avatar_url: null });
      setNotice(t("profile.removed"));
    }
  }

  const summary = Object.values(errors);

  return (
    <div className="space-y-8">
      {notice ? <Notice>{notice}</Notice> : null}
      <ErrorSummary errors={summary} />

      <section aria-labelledby="photo-title" className="flex flex-col gap-4 sm:flex-row sm:items-center">
        <div className="grid size-24 shrink-0 place-items-center overflow-hidden rounded-full bg-primary text-2xl font-bold text-on-primary">
          {me.avatar_url ? (
            // eslint-disable-next-line @next/next/no-img-element -- user-uploaded avatar from /media
            <img src={me.avatar_url} alt="" width={96} height={96} className="size-24 object-cover" />
          ) : (
            (me.full_name || me.email).slice(0, 1).toUpperCase()
          )}
        </div>
        <div className="space-y-2">
          <h2 id="photo-title" className="font-semibold text-text">
            {t("profile.photo")}
          </h2>
          <p className="text-sm text-muted">{t("profile.photoHint")}</p>
          <p className="text-sm text-muted" data-member-since>
            {t("profile.memberSince", {
              date: new Intl.DateTimeFormat(locale === "hi" ? "hi-IN" : "en-IN", {
                dateStyle: "long",
                timeZone: "Asia/Kolkata",
              }).format(new Date(me.date_joined)),
            })}
          </p>
          <div className="flex flex-wrap gap-2">
            <label className={buttonClasses({ variant: "outline", size: "sm", className: "min-h-11 cursor-pointer" })}>
              {me.avatar_url ? t("profile.change") : t("profile.upload")}
              <input
                ref={fileRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={onFile}
                className="sr-only"
              />
            </label>
            {me.avatar_url ? (
              <Button variant="ghost" size="sm" className="min-h-11" onClick={onRemove}>
                {t("profile.remove")}
              </Button>
            ) : null}
          </div>
        </div>
      </section>

      <form onSubmit={onSubmit} className="max-w-xl space-y-5" aria-labelledby="profile-title">
        <h2 id="profile-title" className="text-xl font-semibold text-text">
          {t("profile.title")}
        </h2>
        <TextField
          label={t("profile.fullName")}
          name="full_name"
          autoComplete="name"
          required
          maxLength={150}
          defaultValue={me.full_name}
          error={errors.full_name}
        />
        <TextField label={t("profile.email")} name="email" value={me.email} readOnly hint={t("profile.emailHint")} />
        <div className="space-y-1.5">
          <TextField
            label={t("profile.phone")}
            name="phone"
            type="tel"
            autoComplete="tel"
            inputMode="tel"
            defaultValue={me.phone}
            // a quiet reminder while no phone is given (slice 019 FR-006); nothing requires it
            hint={me.phone ? t("profile.phoneHint") : `${t("profile.phoneMissing")} ${t("profile.phoneHint")}`}
            error={errors.phone}
          />
          {me.phone && me.phone_verified ? (
            <Badge variant="success" data-phone-verified>
              {t("profile.phoneVerified")}
            </Badge>
          ) : null}
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="preferred_language" className="block">
            {t("profile.language")}
          </Label>
          <Select
            id="preferred_language"
            name="preferred_language"
            defaultValue={me.preferred_language}
            aria-describedby="language-hint"
            controlSize="lg"
          >
            <option value="en">English</option>
            <option value="hi" lang="hi">
              हिन्दी
            </option>
          </Select>
          <p id="language-hint" className="text-sm text-muted">
            {t("profile.languageHint")}
          </p>
        </div>
        <Button type="submit" size="lg" disabled={pending}>
          {t("profile.save")}
        </Button>
      </form>
    </div>
  );
}
