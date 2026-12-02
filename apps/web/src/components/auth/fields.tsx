"use client";

import { Eye, EyeOff } from "lucide-react";
import { useTranslations } from "next-intl";
import { type InputHTMLAttributes, type ReactNode, type Ref, useId, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { ErrorText, Help, Label } from "@/components/ui/field";
import { Input } from "@/components/ui/input";

type FieldProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  ref?: Ref<HTMLInputElement>; // React 19: ref is a plain prop, passed through to the input element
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
      <Label htmlFor={fieldId} className="block">
        {label}
      </Label>
      <div className="relative">
        <Input
          id={fieldId}
          controlSize="lg"
          aria-invalid={error ? true : undefined}
          aria-describedby={[hintId, errorId].filter(Boolean).join(" ") || undefined}
          className={trailing ? "pe-12" : undefined}
          {...input}
        />
        {trailing ? <div className="absolute inset-y-0 end-0 flex items-center pe-1">{trailing}</div> : null}
      </div>
      {hint ? <Help id={hintId!}>{hint}</Help> : null}
      {error ? <ErrorText id={errorId!}>{error}</ErrorText> : null}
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
    <Alert variant="danger" title={t("errorSummary")}>
      <ul className="list-disc ps-5">
        {errors.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
    </Alert>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return <Alert variant="success">{children}</Alert>;
}
