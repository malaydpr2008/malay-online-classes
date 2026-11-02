/** Read emails caught by Mailpit (dev/CI) — used to get verification and reset codes in E2E. */
const MAILPIT = process.env.MAILPIT_URL ?? "http://127.0.0.1:8025";

type Summary = { ID: string; Subject: string; Created: string; To: { Address: string }[] };

export function uniqueEmail(tag = "user"): string {
  return `e2e-${tag}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}@example.test`;
}

/** Waits (≤ 15 s) for the newest email to `to` matching `subject`, created after `since`. */
export async function waitForEmail(to: string, opts: { subject?: RegExp; since?: number } = {}) {
  const deadline = Date.now() + 15_000;
  const since = opts.since ?? 0;
  while (Date.now() < deadline) {
    const res = await fetch(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:"${to}"`)}&limit=20`);
    if (res.ok) {
      const { messages = [] } = (await res.json()) as { messages?: Summary[] };
      const match = messages.find(
        (m) => Date.parse(m.Created) >= since - 1000 && (!opts.subject || opts.subject.test(m.Subject)),
      );
      if (match) {
        const full = (await (await fetch(`${MAILPIT}/api/v1/message/${match.ID}`)).json()) as {
          Subject: string;
          Text: string;
        };
        return full;
      }
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  throw new Error(`No email to ${to} within 15 s`);
}

export async function waitForCode(to: string, since: number): Promise<string> {
  const message = await waitForEmail(to, { since, subject: /\d{6}/ });
  const code = message.Text.match(/\b(\d{6})\b/)?.[1];
  if (!code) throw new Error(`No 6-digit code in: ${message.Text}`);
  return code;
}
