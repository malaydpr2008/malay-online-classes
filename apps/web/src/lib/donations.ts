/**
 * "I donated" through the generated API client (browser only; slice 009 contracts/donations-api.md).
 * Route-local: only /donate/tell-us uses it (ESLint keeps it out of blocks and the shell).
 */
import { createApiClient } from "@moc/api-client";
import { getConfig, readCookie } from "@/lib/auth";

export type DonationReport = {
  amount: string;
  name: string;
  message: string;
  show_on_wall: boolean;
  utm_source: string;
  utm_medium: string;
  utm_campaign: string;
  website: string;
};

export type ReportResult = { ok: true } | { ok: false; reason: "invalid" | "limit" | "failed"; fields?: string[] };

let client: ReturnType<typeof createApiClient> | null = null;
function api() {
  client ??= createApiClient({ csrfToken: () => readCookie("csrftoken") });
  return client;
}

export async function reportDonation(report: DonationReport): Promise<ReportResult> {
  await getConfig(); // ensures the CSRF cookie for signed-in Learners
  try {
    const { amount, ...rest } = report;
    const { data, error, response } = await api().POST("/api/v1/donations/intents/", {
      body: { ...rest, amount: amount.trim() === "" ? null : amount.trim() },
    });
    if (data) return { ok: true };
    if (response.status === 429) return { ok: false, reason: "limit" };
    if (response.status === 400) {
      const fields = (error as { fields?: Record<string, unknown> } | undefined)?.fields;
      // a rejected (bot-trapped) report has no fields: show the generic message
      return fields ? { ok: false, reason: "invalid", fields: Object.keys(fields) } : { ok: false, reason: "failed" };
    }
  } catch {
    // network failure: the form keeps what was typed
  }
  return { ok: false, reason: "failed" };
}
