"use client";

import { Eye, EyeOff } from "lucide-react";
import { useTranslations } from "next-intl";
import { type InputHTMLAttributes, type ReactNode, type Ref, useId, useState } from "react";

const inputClass =
  "block min-h-12 w-full rounded-md border border-border bg-surface px-3 text-base text-text " +
  "placeholder:text-muted aria-[invalid=true]:border-danger focus-visible:outline-3 focus-visible:outline-focus";

type FieldProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  ref?: Ref<HTMLInputElement>; // React 19: ref is a plain prop, passed through to <input>
  hint?: string;
  error?: string;
  trailing?: ReactNode;
};

/** Labelled input with hint and error wired to aria-describedby / aria-invalid. */
export function TextField({ label, hint, error, trailing, id, className = "", ...input }: FieldProps) {
  const autoId = useId();
  const fieldId = id ?? autoId;
  const hintId = hint ? `${fieldId}-hint` : undefined;
  const errorId = error ? `${fieldId}-error` : undefined;
  return (
    <div className={`space-y-1.5 ${className}`}>
      <label htmlFor={fieldId} className="block text-sm font-semibold text-text">
        {label}
      </label>
      <div className="relative">
        <input
          id={fieldId}
          aria-invalid={error ? true : undefined}
          aria-describedby={[hintId, errorId].filter(Boolean).join(" ") || undefined}
          className={`${inputClass} ${trailing ? "pr-12" : ""}`}
          {...input}
        />
        {trailing ? <div className="absolute inset-y-0 right-0 flex items-center pr-1">{trailing}</div> : null}
      </div>
      {hint ? (
        <p id={hintId} className="text-sm text-muted">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} className="text-sm font-medium text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export function PasswordField(props: Omit<FieldProps, "type" | "trailing">) {
  const t = useTranslations("auth.common");
  const [visible, setVisible] = useState(false);
  return (
    <TextField
      {...props}
      type={visible ? "text" : "password"}
      trailing={
        <button
          type="button"
          onClick={() => setVisible((v) => !v)}
          aria-pressed={visible}
          aria-label={visible ? t("hidePassword") : t("showPassword")}
          className="grid min-h-11 min-w-11 place-items-center rounded-md text-muted hover:text-text"
        >
          {visible ? <EyeOff aria-hidden="true" className="size-5" /> : <Eye aria-hidden="true" className="size-5" />}
        </button>
      }
    />
  );
}

/** One accessible input for 6-digit codes (works with SMS/email autofill: one-time-code). */
export function CodeField(props: Omit<FieldProps, "type">) {
  return (
    <TextField
      {...props}
      type="text"
      inputMode="numeric"
      autoComplete="one-time-code"
      pattern="[0-9]{6}"
      maxLength={6}
      className="[&_input]:text-center [&_input]:font-mono [&_input]:text-2xl [&_input]:tracking-[0.5em]"
    />
  );
}

/** Lists all errors at the top of a form and announces them. */
export function ErrorSummary({ errors }: { errors: string[] }) {
  const t = useTranslations("auth.common");
  if (!errors.length) return null;
  return (
    <div role="alert" className="rounded-md border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-text">
      <p className="font-semibold">{t("errorSummary")}</p>
      <ul className="mt-1 list-disc pl-5">
        {errors.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
    </div>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <p role="status" className="rounded-md border border-success/40 bg-success/10 px-4 py-3 text-sm text-text">
      {children}
    </p>
  );
}
