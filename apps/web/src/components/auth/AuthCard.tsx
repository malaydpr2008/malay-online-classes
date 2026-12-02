import { cardClasses } from "@/components/ui/card";
import type { ReactNode } from "react";

/** Centered card layout shared by all /auth pages. */
export function AuthCard({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  return (
    <section className="mx-auto w-full max-w-md px-4 py-10 sm:py-16">
      <div className={cardClasses({ className: "p-6 shadow-md sm:p-8" })}>
        <h1 className="text-3xl font-bold tracking-heading text-text">{title}</h1>
        {subtitle ? <p className="mt-2 text-muted">{subtitle}</p> : null}
        <div className="mt-6">{children}</div>
      </div>
    </section>
  );
}
