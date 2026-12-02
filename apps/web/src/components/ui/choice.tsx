import type { InputHTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

// Checkbox, radio and switch (slice 016a). Native inputs: the checkbox and radio keep the browser's mark in our
// primary colour (accent-color), so they stay accessible and themeable without images; the switch is a checkbox with
// role="switch". Each sits in a label row with a 44 px tap height.

type ChoiceProps = Omit<InputHTMLAttributes<HTMLInputElement>, "type"> & { label: ReactNode; hint?: ReactNode };

function ChoiceRow({
  input,
  label,
  hint,
  className,
}: {
  input: ReactNode;
  label: ReactNode;
  hint?: ReactNode;
  className?: string;
}) {
  return (
    <label className={cn("flex min-h-11 cursor-pointer items-start gap-3 py-2.5 text-text", className)}>
      {input}
      <span className="flex flex-1 flex-col gap-0.5">
        <span className="font-medium">{label}</span>
        {hint ? <span className="text-sm text-muted">{hint}</span> : null}
      </span>
    </label>
  );
}

const box = "mt-0.5 size-5 shrink-0 cursor-pointer accent-primary disabled:cursor-not-allowed";

export function Checkbox({ label, hint, className, ...props }: ChoiceProps) {
  return (
    <ChoiceRow
      className={className}
      label={label}
      hint={hint}
      input={<input data-ui="control" type="checkbox" className={box} {...props} />}
    />
  );
}

export function Radio({ label, hint, className, ...props }: ChoiceProps) {
  return (
    <ChoiceRow
      className={className}
      label={label}
      hint={hint}
      input={<input data-ui="control" type="radio" className={box} {...props} />}
    />
  );
}

const track =
  "relative mt-0.5 h-6 w-11 shrink-0 cursor-pointer appearance-none rounded-full bg-border-strong " +
  "transition-colors duration-[var(--duration-fast)] checked:bg-primary disabled:cursor-not-allowed disabled:opacity-50 " +
  "before:absolute before:start-0.5 before:top-0.5 before:size-5 before:rounded-full before:bg-surface before:shadow-sm " +
  "before:transition-transform before:duration-[var(--duration-fast)] before:content-[''] checked:before:translate-x-5 " +
  "rtl:checked:before:-translate-x-5";

export function Switch({ label, hint, className, ...props }: ChoiceProps) {
  return (
    <ChoiceRow
      className={className}
      label={label}
      hint={hint}
      input={<input data-ui="control" type="checkbox" role="switch" className={track} {...props} />}
    />
  );
}
