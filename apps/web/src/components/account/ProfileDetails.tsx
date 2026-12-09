"use client";

import { useLocale, useTranslations } from "next-intl";
import { type FormEvent, useEffect, useId, useState } from "react";
import { ErrorSummary, Notice } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/choice";
import { Field } from "@/components/ui/field";
import { Input, Select, Textarea } from "@/components/ui/input";
import type { Locale } from "@/i18n/routing";
import {
  type Answer,
  type Profile,
  type ProfileQuestion,
  dismissDetailsNote,
  getProfile,
  saveProfile,
  updateMe,
} from "@/lib/me";
import { useMe } from "./AccountShell";

const BIO_LIMIT = 160;

type Answers = Record<string, Answer>;

function isVisible(question: ProfileQuestion, answers: Answers): boolean {
  const rule = question.shown_if;
  if (!rule) return true;
  const given = answers[rule.question];
  return Array.isArray(given) && given.includes(rule.choice);
}

function isEmpty(value: Answer | undefined): boolean {
  return value == null || value === "" || (Array.isArray(value) && value.length === 0);
}

/**
 * "More about you" on `/me` (slice 019 US2). Every question is optional (owner D6): the form sends the visible
 * questions as they stand (an empty one clears its answer) and leaves hidden ones alone, so an answer hidden by
 * `shown_if` is kept (FR-011). The questions, their wording and the rules come from `GET /api/v1/me/profile/`.
 */
export function ProfileDetails() {
  const t = useTranslations("me.details");
  const locale = useLocale() as Locale;
  const { me, setMe } = useMe();
  const formId = useId();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [failed, setFailed] = useState(false);
  const [answers, setAnswers] = useState<Answers>({});
  const [bio, setBio] = useState(me.bio ?? "");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<string>();

  useEffect(() => {
    let live = true;
    getProfile(locale).then((found) => {
      if (!live) return;
      if (!found) return setFailed(true);
      setProfile(found);
      setAnswers(found.answers as Answers);
    });
    return () => {
      live = false;
    };
  }, [locale]);

  function set(key: string, value: Answer) {
    setAnswers((current) => ({ ...current, [key]: value }));
    setNotice(undefined);
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profile) return;
    setNotice(undefined);
    if (bio.trim().length > BIO_LIMIT) return setErrors({ bio: t("bioTooLong", { limit: BIO_LIMIT }) });
    const sent: Answers = {};
    for (const question of profile.questions) {
      if (isVisible(question, answers)) sent[question.key] = answers[question.key] ?? null;
    }
    setPending(true);
    const saved = await saveProfile(sent, locale);
    const bioResult = bio.trim() === (me.bio ?? "") ? null : await updateMe({ bio: bio.trim() });
    setPending(false);
    const found: Record<string, string> = {};
    for (const key of Object.keys(saved.errors ?? {})) found[key] = t("invalid");
    if (bioResult?.errors) found.bio = bioResult.errors.bio ? t("bioTooLong", { limit: BIO_LIMIT }) : t("failed");
    if (!saved.profile && !saved.errors) found.form = t("failed");
    setErrors(found);
    if (saved.profile) {
      setProfile(saved.profile);
      setAnswers(saved.profile.answers as Answers);
    }
    if (bioResult?.me) {
      setMe(bioResult.me);
      setBio(bioResult.me.bio);
    }
    if (!Object.keys(found).length) setNotice(t("saved"));
  }

  async function onDismiss() {
    if (await dismissDetailsNote()) setMe({ ...me, details_note_dismissed: true });
  }

  const titleId = `${formId}-title`;
  const empty = profile ? Object.values(profile.answers).every((value) => isEmpty(value as Answer)) && !me.bio : false;
  const summary = profile
    ? [
        ...profile.questions.filter((q) => errors[q.key]).map((q) => `${q.label}: ${errors[q.key]}`),
        ...(errors.bio ? [errors.bio] : []),
        ...(errors.form ? [errors.form] : []),
      ]
    : [];

  return (
    <section aria-labelledby={titleId} className="mt-12 max-w-xl space-y-5" data-profile-details>
      <div className="space-y-1">
        <h2 id={titleId} className="text-xl font-semibold text-text">
          {t("title")}
        </h2>
        <p className="text-sm text-muted">{t("intro")}</p>
      </div>

      {empty && !me.details_note_dismissed ? (
        <Alert
          variant="info"
          title={t("noteTitle")}
          action={
            <Button variant="ghost" size="sm" className="min-h-11" onClick={onDismiss} data-details-note-dismiss>
              {t("noteDismiss")}
            </Button>
          }
        >
          <p data-details-note>{t("noteBody")}</p>
        </Alert>
      ) : null}

      {failed ? <Alert variant="warning">{t("loadFailed")}</Alert> : null}
      {!profile && !failed ? <p className="text-sm text-muted">{t("loading")}</p> : null}

      {profile ? (
        <form onSubmit={onSubmit} className="space-y-6" aria-labelledby={titleId} noValidate>
          {notice ? <Notice>{notice}</Notice> : null}
          <ErrorSummary errors={summary} />
          {profile.questions.map((question) =>
            isVisible(question, answers) && (question.kind === "text" || question.choices.length > 0) ? (
              <Question
                key={question.key}
                question={question}
                value={answers[question.key]}
                error={errors[question.key]}
                choose={t("choose")}
                onChange={(value) => set(question.key, value)}
                id={`${formId}-${question.key}`}
              />
            ) : null,
          )}
          <Field
            id={`${formId}-bio`}
            label={t("bio")}
            help={`${t("bioHint", { limit: BIO_LIMIT })} ${t("counter", { count: bio.trim().length, limit: BIO_LIMIT })}`}
            error={errors.bio}
          >
            {(control) => (
              <Textarea
                {...control}
                name="bio"
                rows={3}
                value={bio}
                onChange={(event) => {
                  setBio(event.target.value);
                  setNotice(undefined);
                }}
              />
            )}
          </Field>
          <Button type="submit" size="lg" disabled={pending}>
            {t("save")}
          </Button>
        </form>
      ) : null}
    </section>
  );
}

function Question({
  question,
  value,
  error,
  choose,
  onChange,
  id,
}: {
  question: ProfileQuestion;
  value: Answer | undefined;
  error?: string;
  choose: string;
  onChange: (value: Answer) => void;
  id: string;
}) {
  if (question.kind === "text") {
    return (
      <Field id={id} label={question.label} help={question.hint || undefined} error={error}>
        {(control) => (
          <Input
            {...control}
            name={question.key}
            controlSize="lg"
            maxLength={question.max_length ?? undefined}
            value={typeof value === "string" ? value : ""}
            onChange={(event) => onChange(event.target.value)}
          />
        )}
      </Field>
    );
  }
  const chosen = Array.isArray(value) ? value : [];
  if (question.kind === "choice") {
    return (
      <Field id={id} label={question.label} help={question.hint || undefined} error={error}>
        {(control) => (
          <Select
            {...control}
            name={question.key}
            controlSize="lg"
            value={chosen[0] ?? ""}
            onChange={(event) => onChange(event.target.value ? [event.target.value] : [])}
          >
            <option value="">{choose}</option>
            {question.choices.map((choice) => (
              <option key={choice.key} value={choice.key}>
                {choice.label}
              </option>
            ))}
          </Select>
        )}
      </Field>
    );
  }
  // several choices (`multi`, `subjects`): checkboxes in a fieldset
  const hintId = question.hint ? `${id}-hint` : undefined;
  return (
    <fieldset aria-describedby={hintId} aria-invalid={error ? true : undefined} className="space-y-1">
      <legend className="text-sm font-semibold text-text">{question.label}</legend>
      {question.hint ? (
        <p id={hintId} className="text-sm text-muted">
          {question.hint}
        </p>
      ) : null}
      <div className="grid gap-x-4 sm:grid-cols-2">
        {question.choices.map((choice) => (
          <Checkbox
            key={choice.key}
            name={question.key}
            value={choice.key}
            label={choice.label}
            checked={chosen.includes(choice.key)}
            onChange={(event) =>
              onChange(event.target.checked ? [...chosen, choice.key] : chosen.filter((key) => key !== choice.key))
            }
          />
        ))}
      </div>
      {error ? <p className="text-sm font-medium text-danger">{error}</p> : null}
    </fieldset>
  );
}
