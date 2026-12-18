/**
 * Browser-side auth helpers over allauth headless (contracts/auth-flows.md).
 * Only imported by auth/account pages (dynamic chunk) — never by the shared shell.
 */
import { type authComponents, createAuthClient } from "@moc/api-client";
import { LOCALE_COOKIE, LOCALE_COOKIE_MAX_AGE, type Locale } from "@/i18n/routing";

type S = authComponents["schemas"];

/** allauth's user plus the fields our HeadlessAdapter adds (accounts/adapters.py). */
export type MocUser = S["User"] & {
  full_name: string;
  preferred_language: Locale;
  avatar_url: string | null;
  is_staff: boolean;
  roles: string[];
};

export type AuthError = { code: string; message: string; param?: string };

export type AuthResult = {
  status: number;
  user: MocUser | null;
  /** id of the flow the user must complete next (e.g. "verify_email", "mfa_authenticate") */
  pendingFlow: string | null;
  errors: AuthError[];
};

const CLIENT = { params: { path: { client: "browser" as const } } };

export function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const match = document.cookie.split("; ").find((c) => c.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.slice(name.length + 1)) : undefined;
}

let client: ReturnType<typeof createAuthClient> | null = null;
function api() {
  client ??= createAuthClient({
    csrfToken: () => readCookie("csrftoken"),
    headers: { "Accept-Language": document.documentElement.lang || "en" },
  });
  return client;
}

/** allauth answers every auth call with {status, data, meta, errors}; normalise it. */
function toResult(status: number, body: unknown): AuthResult {
  const b = (body ?? {}) as {
    data?: { user?: MocUser; flows?: { id: string; is_pending?: boolean }[] };
    errors?: AuthError[];
  };
  return {
    status,
    user: b.data?.user ?? null,
    pendingFlow: b.data?.flows?.find((f) => f.is_pending)?.id ?? null,
    errors: b.errors ?? [],
  };
}

async function call(promise: Promise<{ response: Response; data?: unknown; error?: unknown }>) {
  try {
    const { response, data, error } = await promise;
    return toResult(response.status, data ?? error);
  } catch {
    return { status: 0, user: null, pendingFlow: null, errors: [{ code: "network", message: "" }] } as AuthResult;
  }
}

/** Ensures the CSRF cookie exists (allauth's config endpoint sets it) and returns the config. */
export async function getConfig() {
  const { data } = await api().GET("/_allauth/{client}/v1/config", CLIENT);
  return data?.data;
}

export const getSession = () => call(api().GET("/_allauth/{client}/v1/auth/session", CLIENT));

export async function signOut() {
  await getConfig();
  return call(api().DELETE("/_allauth/{client}/v1/auth/session", CLIENT));
}

export async function signUp(input: {
  email: string;
  password?: string; // optional since slice 026g (Q4): sign in by an emailed code instead
  full_name: string;
  accept_terms: boolean;
}) {
  await getConfig();
  // full_name / accept_terms are our extra sign-up fields (accounts/forms.py), not in allauth's spec
  return call(api().POST("/_allauth/{client}/v1/auth/signup", { ...CLIENT, body: input as S["Signup"] }));
}

export async function verifyEmail(code: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/email/verify", { ...CLIENT, body: { key: code } }));
}

export async function resendVerification() {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/email/verify/resend", CLIENT));
}

export async function signIn(email: string, password: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/login", { ...CLIENT, body: { email, password } }));
}

/** Sign in by an emailed code (slice 026g): same answer whether or not the email has an account. */
export async function requestLoginCode(email: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/code/request", { ...CLIENT, body: { email } }));
}

export async function confirmLoginCode(code: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/code/confirm", { ...CLIENT, body: { code } }));
}

export async function authenticate2fa(code: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/2fa/authenticate", { ...CLIENT, body: { code } }));
}

export async function requestPasswordReset(email: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/password/request", { ...CLIENT, body: { email } }));
}

export async function resetPassword(code: string, password: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/password/reset", { ...CLIENT, body: { key: code, password } }));
}

export async function providerSignup(input: { email: string; full_name: string; accept_terms: boolean }) {
  await getConfig();
  // full_name / accept_terms: our sign-up form fields also apply to social sign-ups without email
  return call(
    api().POST("/_allauth/{client}/v1/auth/provider/signup", {
      ...CLIENT,
      body: input as S["ProviderSignup"],
    }),
  );
}

/** Social providers enabled on the server (buttons are only shown for these). */
export async function getProviders(): Promise<{ id: string; name: string }[]> {
  const config = await getConfig();
  const social = (config as { socialaccount?: { providers?: { id: string; name: string }[] } } | undefined)
    ?.socialaccount;
  return social?.providers ?? [];
}

// ── account management (signed-in) ────────────────────────────────────────────────────────

export type ConnectedAccount = { uid: string; display: string; provider: { id: string; name: string } };

export async function listProviderAccounts(): Promise<ConnectedAccount[]> {
  const { data } = await api().GET("/_allauth/{client}/v1/account/providers", CLIENT);
  return ((data as { data?: ConnectedAccount[] } | undefined)?.data ?? []) as ConnectedAccount[];
}

export async function disconnectProvider(provider: string, account: string) {
  await getConfig();
  return call(api().DELETE("/_allauth/{client}/v1/account/providers", { ...CLIENT, body: { provider, account } }));
}

export async function changePassword(newPassword: string, currentPassword?: string) {
  await getConfig();
  const body = currentPassword
    ? { current_password: currentPassword, new_password: newPassword }
    : { new_password: newPassword };
  return call(api().POST("/_allauth/{client}/v1/account/password/change", { ...CLIENT, body }));
}

// ── two-step verification (TOTP + recovery codes) ─────────────────────────────────────────

/** allauth asks for a fresh confirmation before security changes: 401 while still signed in. */
export function needsReauth(result: AuthResult): boolean {
  return result.status === 401 && result.user !== null;
}

async function raw(promise: Promise<{ response: Response; data?: unknown; error?: unknown }>) {
  try {
    const { response, data, error } = await promise;
    const body = (data ?? error ?? {}) as { data?: unknown; meta?: Record<string, unknown> };
    return { status: response.status, body, result: toResult(response.status, body) };
  } catch {
    return { status: 0, body: {}, result: toResult(0, { errors: [{ code: "network", message: "" }] }) };
  }
}

export type TwoFactorStatus = { totp: boolean; recoveryUnused: number | null };

export async function getTwoFactorStatus(): Promise<TwoFactorStatus | null> {
  const { status, body } = await raw(api().GET("/_allauth/{client}/v1/account/authenticators", CLIENT));
  if (status !== 200) return null;
  const list = (body.data ?? []) as { type: string; unused_code_count?: number }[];
  const codes = list.find((a) => a.type === "recovery_codes");
  return { totp: list.some((a) => a.type === "totp"), recoveryUnused: codes?.unused_code_count ?? null };
}

/** A new secret + otpauth:// URL to show as a QR code (allauth answers 404 "not set up yet"). */
export async function startTotpSetup(): Promise<{ secret: string; url: string } | null> {
  const { status, body } = await raw(api().GET("/_allauth/{client}/v1/account/authenticators/totp", CLIENT));
  const meta = body.meta as { secret?: string; totp_url?: string } | undefined;
  return status === 404 && meta?.secret && meta.totp_url ? { secret: meta.secret, url: meta.totp_url } : null;
}

export async function activateTotp(code: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/account/authenticators/totp", { ...CLIENT, body: { code } }));
}

export async function deactivateTotp() {
  await getConfig();
  return call(api().DELETE("/_allauth/{client}/v1/account/authenticators/totp", CLIENT));
}

/** Unused recovery codes; `result` carries a reauthentication requirement (401) if any. */
export async function getRecoveryCodes(): Promise<{ codes: string[] | null; result: AuthResult }> {
  const { status, body, result } = await raw(
    api().GET("/_allauth/{client}/v1/account/authenticators/recovery-codes", CLIENT),
  );
  const data = body.data as { unused_codes?: string[] } | undefined;
  return { codes: status === 200 ? (data?.unused_codes ?? []) : null, result };
}

export async function regenerateRecoveryCodes() {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/account/authenticators/recovery-codes", CLIENT));
}

export async function reauthenticate(password: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/reauthenticate", { ...CLIENT, body: { password } }));
}

export async function reauthenticate2fa(code: string) {
  await getConfig();
  return call(api().POST("/_allauth/{client}/v1/auth/2fa/reauthenticate", { ...CLIENT, body: { code } }));
}

/** Remember the signed-in user's language so "/" opens in it (proxy rule, research R11). */
export function syncLocaleCookie(locale: Locale) {
  document.cookie = `${LOCALE_COOKIE}=${locale}; path=/; max-age=${LOCALE_COOKIE_MAX_AGE}; samesite=lax`;
}

/** Only same-origin relative paths are allowed as post-login targets (no open redirects). */
export function safeNext(next: string | null | undefined, fallback = "/"): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.includes("\\")) return fallback;
  try {
    const url = new URL(next, "http://same.origin");
    return url.origin === "http://same.origin" ? url.pathname + url.search + url.hash : fallback;
  } catch {
    return fallback;
  }
}

/** Map allauth error codes to message keys under `auth.errors.*` (fallback: generic). */
export const KNOWN_ERROR_CODES = [
  "email_password_mismatch",
  "too_many_login_attempts",
  "invalid_code",
  "incorrect_code",
  "email_taken",
  "password_too_short",
  "password_too_common",
  "password_entirely_numeric",
  "password_too_similar",
  "invalid",
  "required",
  "rate_limited",
  "cannot_delete_authenticator",
  "network",
] as const;

export function errorKey(error: AuthError): string {
  if ((KNOWN_ERROR_CODES as readonly string[]).includes(error.code)) return `errors.${error.code}`;
  return "errors.generic";
}

export function isRateLimited(result: AuthResult): boolean {
  return result.status === 429 || result.errors.some((e) => e.code === "too_many_login_attempts");
}
