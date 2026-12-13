"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { ErrorSummary, TextField } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Button, buttonClasses } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { Input, Select, Textarea } from "@/components/ui/input";
import { Link } from "@/i18n/navigation";
import { type Application, getApplication, getSetu, KINDS, type Place, sendApplication } from "@/lib/setu";
import { Loading, Part, useProblem } from "./parts";
import { TelegramFirst } from "./TelegramFirst";

const MAX_BYTES = 5 * 1024 * 1024;
const TEXTS = ["name", "city", "address", "phone", "teaches"] as const;
type Name = (typeof TEXTS)[number] | "kind" | "paper";
type State = "loading" | "failed" | "closed" | "telegram" | "form" | "sent";

/** `/institute/apply` and, with `slug`, the same application corrected (024 US1). */
export function ApplyForm({ slug }: { slug?: string }) {
  const t = useTranslations("setu");
  const problem = useProblem();
  const [state, setState] = useState<State>("loading");
  const [before, setBefore] = useState<Application>();
  const [place, setPlace] = useState<Place>();
  const [errors, setErrors] = useState<Partial<Record<Name | "form", string>>>({});
  const [pending, setPending] = useState(false);
  const sent = useRef<HTMLHeadingElement>(null);

  const load = useCallback(
    () =>
      Promise.all([getSetu(), slug ? getApplication(slug) : undefined]).then(([{ data }, mine]) => {
        if (!data || (mine && !mine.data)) setState("failed");
        else {
          setBefore(mine?.data);
          setPlace(data.institutes.find((one) => one.slug === slug));
          setState(!slug && !data.may_apply ? "closed" : data.telegram ? "form" : "telegram");
        }
        return Boolean(data?.telegram);
      }),
    [slug],
  );

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    if (state === "sent") sent.current?.focus();
  }, [state]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const paper = form.get("paper") as File;
    const found: typeof errors = {};
    for (const name of TEXTS) if (!String(form.get(name) ?? "").trim()) found[name] = t("errors.required");
    if (!paper.size) {
      form.delete("paper"); // an empty file input sends an empty file
      if (!slug) found.paper = t("errors.required");
    } else if (paper.size > MAX_BYTES) found.paper = t("errors.too_large");
    setErrors(found);
    if (Object.keys(found).length) return;

    setPending(true);
    const answer = await sendApplication(form, slug);
    setPending(false);
    if (answer.data) return setState("sent");
    if (answer.code === "telegram_missing") return setState("telegram");
    const refused: typeof errors = {};
    for (const [name, reasons] of Object.entries(answer.fields ?? {})) {
      const code = name === "phone" ? "phone" : name === "paper" ? reasons[0] : "required";
      refused[name as Name] = problem({ code, status: 400 });
    }
    setErrors(Object.keys(refused).length ? refused : { form: problem(answer) });
  }

  const title = t(slug ? "apply.againTitle" : "apply.title");
  if (state === "sent") {
    return (
      <div className="max-w-xl space-y-4" data-testid="setu-sent">
        <h2 ref={sent} tabIndex={-1} className="text-xl font-semibold text-text">
          {t("apply.sentTitle")}
        </h2>
        <p className="text-text">{t("apply.sentBody")}</p>
        <Link href="/institute/work" prefetch={false} className={buttonClasses({ variant: "outline" })}>
          {t("apply.back")}
        </Link>
      </div>
    );
  }
  return (
    <Part title={title} intro={t("apply.intro")}>
      {state === "loading" ? (
        <Loading />
      ) : state === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : state === "closed" ? (
        <Alert>{t("apply.closed")}</Alert>
      ) : state === "telegram" ? (
        <TelegramFirst title={t("apply.telegramTitle")} body={t("apply.telegramBody")} onContinue={load} />
      ) : (
        <form onSubmit={onSubmit} noValidate className="max-w-xl space-y-5" aria-label={title}>
          {place?.status === "declined" ? (
            <Alert variant="warning">{t("apply.declined", { reason: place.reason })}</Alert>
          ) : null}
          <ErrorSummary errors={Object.values(errors)} />
          <Field id="setu-kind" label={t("fields.kind")} error={errors.kind}>
            {(control) => (
              <Select {...control} name="kind" defaultValue={before?.kind ?? "coaching"} controlSize="lg">
                {KINDS.map((kind) => (
                  <option key={kind} value={kind}>
                    {t(`kinds.${kind}`)}
                  </option>
                ))}
              </Select>
            )}
          </Field>
          <TextField
            label={t("fields.name")}
            name="name"
            maxLength={120}
            autoComplete="organization"
            defaultValue={before?.name}
            error={errors.name}
          />
          <TextField
            label={t("fields.city")}
            name="city"
            maxLength={80}
            autoComplete="address-level2"
            defaultValue={before?.city}
            error={errors.city}
          />
          <TextField
            label={t("fields.address")}
            name="address"
            maxLength={300}
            autoComplete="street-address"
            defaultValue={before?.address}
            error={errors.address}
          />
          <TextField
            label={t("fields.phone")}
            name="phone"
            type="tel"
            inputMode="tel"
            maxLength={32}
            defaultValue={before?.phone}
            error={errors.phone}
          />
          <Field id="setu-teaches" label={t("fields.teaches")} help={t("fields.teachesHint")} error={errors.teaches}>
            {(control) => (
              <Textarea {...control} name="teaches" rows={3} maxLength={500} defaultValue={before?.teaches} />
            )}
          </Field>
          <Field
            id="setu-paper"
            label={t("fields.paper")}
            help={
              <>
                {slug ? `${t("fields.paperKept")} ` : null}
                {t("fields.paperHint")}
              </>
            }
            error={errors.paper}
          >
            {(control) => (
              <Input {...control} name="paper" type="file" accept="image/jpeg,image/png,image/webp,application/pdf" />
            )}
          </Field>
          <Button type="submit" size="lg" loading={pending}>
            {t(slug ? "apply.sendAgain" : "apply.send")}
          </Button>
        </form>
      )}
    </Part>
  );
}
