"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { browserApi } from "@/lib/api";

type State = "ok" | "degraded" | "down" | "unavailable";

const DOT: Record<State, string> = {
  ok: "bg-success",
  degraded: "bg-warning",
  down: "bg-danger",
  unavailable: "bg-danger",
};

/** Development-only badge: polls the API readiness endpoint through @moc/api-client (US3). */
export function DevStatus({ intervalMs = 15_000 }: { intervalMs?: number }) {
  const t = useTranslations("footer.devStatus");
  const [state, setState] = useState<State | null>(null);

  useEffect(() => {
    const api = browserApi();
    let alive = true;
    async function poll() {
      try {
        // 503 responses still carry a ServiceStatus body, typed as `error` by openapi-fetch
        const { data, error } = await api.GET("/api/v1/health/");
        const status = (data ?? error)?.status;
        if (alive) setState(status ?? "unavailable");
      } catch {
        if (alive) setState("unavailable");
      }
    }
    void poll();
    const timer = setInterval(poll, intervalMs);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [intervalMs]);

  if (!state) return null;
  return (
    <p
      role="status"
      aria-label={`${t("label")}: ${t(state)}`}
      data-testid="dev-status"
      data-state={state}
      className="inline-flex items-center gap-2 rounded-full border border-border px-2.5 py-1 text-xs font-medium text-muted"
    >
      <span aria-hidden="true" className={`size-2 rounded-full ${DOT[state]}`} />
      {t(state)}
    </p>
  );
}
