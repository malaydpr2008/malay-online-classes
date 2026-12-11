"use client";

import { useTranslations } from "next-intl";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { CodeField, ErrorSummary, Notice } from "@/components/auth/fields";
import { Button } from "@/components/ui/button";
import { checkCode, sendCode } from "@/lib/setu";
import { useProblem } from "./parts";

/** The head's second step (024 US3): our bot sends six digits, once a week on each device. */
export function CodeStep({ onDone }: { onDone: () => Promise<unknown> }) {
  const t = useTranslations("setu.gate");
  const problem = useProblem();
  const [sent, setSent] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string>();
  const field = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (sent) field.current?.focus();
  }, [sent]);

  async function send() {
    setPending(true);
    setError(undefined);
    const answer = await sendCode();
    setPending(false);
    if (answer.status === 204) {
      if (field.current) field.current.value = "";
      return setSent(true);
    }
    // the bot was blocked or disconnected meanwhile: the frame asks for Telegram again
    if (answer.code === "telegram_missing") return void (await onDone());
    setError(problem(answer));
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code") ?? "").replace(/\D/g, "");
    setPending(true);
    setError(undefined);
    const answer = await checkCode(code);
    if (answer.status === 204) return void (await onDone());
    setPending(false);
    setError(answer.code === "wrong" || answer.code === "expired" ? t(answer.code) : problem(answer));
  }

  return (
    <div className="max-w-md space-y-5" data-testid="setu-code">
      <h2 className="text-xl font-semibold text-text">{t("codeTitle")}</h2>
      <p className="text-text">{t("codeBody")}</p>
      <ErrorSummary errors={error ? [error] : []} />
      {sent ? (
        <>
          <Notice>{t("sent")}</Notice>
          <form onSubmit={onSubmit} className="space-y-5">
            <CodeField ref={field} label={t("code")} name="code" required />
            <div className="flex flex-wrap gap-3">
              <Button type="submit" size="lg" loading={pending}>
                {t("check")}
              </Button>
              <Button variant="outline" size="lg" disabled={pending} onClick={() => void send()}>
                {t("sendAgain")}
              </Button>
            </div>
          </form>
        </>
      ) : (
        <Button size="lg" loading={pending} onClick={() => void send()}>
          {t("send")}
        </Button>
      )}
    </div>
  );
}
