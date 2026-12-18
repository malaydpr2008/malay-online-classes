"use client";

import { useEffect, useRef, useState } from "react";
import { getConfig, readCookie } from "@/lib/auth";

const REDIRECT = "/_allauth/browser/v1/auth/provider/redirect";

/**
 * Another site asked for Google straight away (slice 026g, FR-004, research R3): start the same
 * provider sign-in the main site's own button starts (so staff 2FA and account joining keep working),
 * with nothing to read or press. The button is there only while the page waits, or without script.
 */
export function ProviderHandoff({
  provider,
  callback,
  label,
  button,
}: {
  provider: string;
  callback: string;
  label: string;
  button: string;
}) {
  const form = useRef<HTMLFormElement>(null);
  const [csrf, setCsrf] = useState("");

  useEffect(() => {
    getConfig()
      .catch(() => undefined)
      .then(() => setCsrf(readCookie("csrftoken") ?? ""));
  }, []);

  useEffect(() => {
    if (csrf) form.current?.submit();
  }, [csrf]);

  return (
    <form ref={form} method="post" action={REDIRECT} className="space-y-4 text-center">
      <input type="hidden" name="provider" value={provider} />
      <input type="hidden" name="callback_url" value={callback} />
      <input type="hidden" name="process" value="login" />
      <input type="hidden" name="csrfmiddlewaretoken" value={csrf} />
      <p role="status" aria-live="polite" className="text-lg font-semibold text-text">
        {label}
      </p>
      <button type="submit" className="min-h-11 text-sm text-muted underline">
        {button}
      </button>
    </form>
  );
}
