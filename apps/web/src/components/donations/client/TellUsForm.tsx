"use client";

import { type FormEvent, useId, useRef, useState } from "react";
import { reportDonation } from "@/lib/donations";
import { Input, Textarea } from "@/components/ui/input";
import { Checkbox } from "@/components/ui/choice";
import { Label } from "@/components/ui/field";
import { buttonClasses } from "@/components/ui/button";
import { cardClasses } from "@/components/ui/card";

const NAME_MAX = 60;
const MESSAGE_MAX = 280;

export type TellUsLabels = {
  amount: string;
  name: string;
  message: string;
  wall: string;
  wallNote: string;
  submit: string;
  thanks: string;
  later: string;
  error: string;
  amountInvalid: string;
  back: string;
};

function utmFromPage(): { utm_source: string; utm_medium: string; utm_campaign: string } {
  const params = new URLSearchParams(window.location.search);
  return {
    utm_source: (params.get("utm_source") ?? "").slice(0, 100),
    utm_medium: (params.get("utm_medium") ?? "").slice(0, 100),
    utm_campaign: (params.get("utm_campaign") ?? "").slice(0, 100),
  };
}

/**
 * "I donated — tell us" (slice 009 US3): every field optional, no email or phone. The server decides
 * validity, limits and what may ever be shown; this form only sends and reports back. The hidden
 * `website` field is a bot trap (people never see or fill it).
 */
export function TellUsForm({ labels, backHref }: { labels: TellUsLabels; backHref: string }) {
  const id = useId();
  const [state, setState] = useState<"ready" | "sending" | "sent">("ready");
  const [error, setError] = useState<string | null>(null);
  const [amountError, setAmountError] = useState(false);
  const statusRef = useRef<HTMLParagraphElement>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (key: string) => String(form.get(key) ?? "");
    setState("sending");
    setError(null);
    setAmountError(false);
    const result = await reportDonation({
      amount: text("amount"),
      name: text("name"),
      message: text("message"),
      show_on_wall: form.get("show_on_wall") === "on",
      website: text("website"),
      ...utmFromPage(),
    });
    if (result.ok) {
      setState("sent");
      requestAnimationFrame(() => statusRef.current?.focus());
      return;
    }
    setState("ready");
    if (result.reason === "invalid" && result.fields?.includes("amount")) {
      setAmountError(true);
      return;
    }
    setError(result.reason === "limit" ? labels.later : labels.error);
  }

  if (state === "sent") {
    return (
      <div className="rounded-xl border border-border bg-surface p-6 text-text" data-testid="tell-us-thanks">
        <p ref={statusRef} tabIndex={-1} role="status" className="text-lg font-semibold text-text">
          {labels.thanks}
        </p>
        <a href={backHref} className="mt-4 inline-block font-semibold underline underline-offset-4">
          {labels.back}
        </a>
      </div>
    );
  }

  return (
    <form
      onSubmit={onSubmit}
      noValidate
      data-testid="tell-us-form"
      className={cardClasses({ className: "flex flex-col gap-5 p-6" })}
    >
      <div>
        <Label htmlFor={`${id}-amount`}>{labels.amount}</Label>
        <Input
          id={`${id}-amount`}
          name="amount"
          inputMode="decimal"
          autoComplete="off"
          aria-invalid={amountError || undefined}
          aria-describedby={amountError ? `${id}-amount-error` : undefined}
          className="mt-1.5 max-w-48"
        />
        {amountError && (
          <p id={`${id}-amount-error`} className="mt-1 text-sm text-danger">
            {labels.amountInvalid}
          </p>
        )}
      </div>
      <div>
        <Label htmlFor={`${id}-name`}>{labels.name}</Label>
        <Input id={`${id}-name`} name="name" maxLength={NAME_MAX} autoComplete="name" className="mt-1.5" />
      </div>
      <div>
        <Label htmlFor={`${id}-message`}>{labels.message}</Label>
        <Textarea id={`${id}-message`} name="message" maxLength={MESSAGE_MAX} rows={3} className="mt-1.5" />
      </div>
      <div>
        <Checkbox
          id={`${id}-wall`}
          name="show_on_wall"
          aria-describedby={`${id}-wall-note`}
          label={labels.wall}
          className="py-0"
        />
        <p id={`${id}-wall-note`} className="ms-8 text-sm text-muted">
          {labels.wallNote}
        </p>
      </div>
      {/* bot trap: off-screen, out of the tab order, ignored by assistive tech and autofill */}
      <div aria-hidden="true" className="absolute -start-[9999px] size-px overflow-hidden">
        <label htmlFor={`${id}-website`}>Website</label>
        <input id={`${id}-website`} name="website" tabIndex={-1} autoComplete="off" />
      </div>
      {error && (
        <p role="alert" className="text-danger">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={state === "sending"}
        className={buttonClasses({ variant: "accent", size: "lg", className: "self-start" })}
      >
        {labels.submit}
      </button>
    </form>
  );
}
