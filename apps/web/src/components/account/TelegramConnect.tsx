"use client";

import { useTranslations } from "next-intl";
import { useCallback, useEffect, useState } from "react";
import { ErrorSummary, Notice } from "@/components/auth/fields";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonClasses } from "@/components/ui/button";
import { Checkbox, Switch } from "@/components/ui/choice";
import { Link } from "@/i18n/navigation";
import {
  disconnectTelegram,
  getTelegram,
  newTelegramLink,
  setTelegramUpdates,
  type TelegramLink,
  type TelegramState,
} from "@/lib/me";
import { QrCode } from "./QrCode";
import { TelegramGroups } from "./TelegramGroups";

const POLL_MS = 3000;

/**
 * `/me/telegram` (slice 020): the tick gives a one-use link to our bot; while that link lives the page asks every
 * 3 seconds (not while hidden) whether Start was pressed and the phone shared, so it changes by itself (FR-007).
 * `required`: where it isn't optional (institutes, slice 024), the words that say so are left out.
 * Coming back to the page always asks once more. What counts as connected or verified is the API's answer only.
 */
export function TelegramConnect({ required = false }: { required?: boolean }) {
  const t = useTranslations("me.telegram");
  const [state, setState] = useState<TelegramState | "unavailable" | "failed" | null>(null);
  const [link, setLink] = useState<TelegramLink | null>(null);
  const [waiting, setWaiting] = useState(false); // the link is live and there is something left to happen
  const [notice, setNotice] = useState<string>();
  const [error, setError] = useState<string>();

  const refresh = useCallback(async () => {
    const found = await getTelegram();
    // a failed question while something is shown changes nothing; the next one answers
    setState((shown) => found ?? shown ?? "failed");
    if (found && found !== "unavailable" && found.phone === "verified") setWaiting(false);
  }, []);

  useEffect(() => {
    const ask = () => {
      if (!document.hidden) void refresh();
    };
    ask();
    document.addEventListener("visibilitychange", ask);
    return () => document.removeEventListener("visibilitychange", ask);
  }, [refresh]);

  useEffect(() => {
    if (!waiting || !link) return;
    const ends = Date.parse(link.expires_at);
    const timer = setInterval(() => {
      if (Date.now() >= ends) return setWaiting(false);
      if (!document.hidden) void refresh();
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [waiting, link, refresh]);

  async function onTick(ticked: boolean) {
    setError(undefined);
    setNotice(undefined);
    setLink(null);
    setWaiting(false);
    if (!ticked) return;
    const result = await newTelegramLink();
    if (result.link) {
      setLink(result.link);
      return setWaiting(true);
    }
    if (result.status === 409) return void refresh(); // connected meanwhile, in another tab
    setError(t(result.status === 429 ? "tooMany" : "failed"));
  }

  async function onUpdates(on: boolean) {
    setError(undefined);
    const before = state;
    // shown at once; put back when the API refuses
    setState((shown) => (shown && typeof shown === "object" ? { ...shown, updates: on } : shown));
    const next = await setTelegramUpdates(on);
    setState(next ?? before);
    if (!next) setError(t("failed"));
  }

  async function onDisconnect() {
    setError(undefined);
    if (!(await disconnectTelegram())) return setError(t("failed"));
    setLink(null);
    setWaiting(false);
    setNotice(t("disconnected"));
    await refresh();
  }

  return (
    <div className="max-w-xl space-y-6" data-telegram>
      <div className="space-y-2">
        <h2 className="text-xl font-semibold text-text">{t("title")}</h2>
        {required ? null : <p className="text-muted">{t("intro")}</p>}
      </div>
      {notice ? <Notice>{notice}</Notice> : null}
      <ErrorSummary errors={error ? [error] : []} />
      {state === null ? (
        <p role="status" className="text-muted">
          {t("loading")}
        </p>
      ) : state === "failed" ? (
        <Alert variant="warning">{t("loadFailed")}</Alert>
      ) : state === "unavailable" ? (
        <Alert>{t("unavailable")}</Alert>
      ) : state.connected ? (
        <>
          <Connected state={state} onUpdates={onUpdates} onDisconnect={onDisconnect} />
          <TelegramGroups />
        </>
      ) : (
        <Connect link={link} waiting={waiting} onTick={onTick} />
      )}
    </div>
  );
}

function Connect({
  link,
  waiting,
  onTick,
}: {
  link: TelegramLink | null;
  waiting: boolean;
  onTick: (ticked: boolean) => Promise<void>;
}) {
  const t = useTranslations("me.telegram");
  const [ticked, setTicked] = useState(false);
  const [pending, setPending] = useState(false);
  const expired = link !== null && !waiting;

  async function change(next: boolean) {
    setTicked(next);
    setPending(true);
    await onTick(next);
    setPending(false);
  }

  return (
    <div className="space-y-5">
      <Checkbox
        checked={ticked && !expired}
        disabled={pending}
        onChange={(event) => void change(event.target.checked)}
        label={t("consent")}
        hint={t("consentHint")}
      />
      {expired ? <Alert variant="warning">{t("expired")}</Alert> : null}
      {link && waiting ? (
        <>
          <a
            href={link.url}
            target="_blank"
            rel="noopener noreferrer"
            className={buttonClasses({ variant: "primary", size: "lg" })}
            data-telegram-open
          >
            {t("open")}
          </a>
          <div className="space-y-2">
            <h3 className="font-semibold text-text">{t("stepsTitle")}</h3>
            <ol className="list-decimal space-y-1 ps-5 text-text">
              <li>{t("step1", { bot: `@${new URL(link.url).pathname.slice(1)}` })}</li>
              <li>{t("step2")}</li>
              <li>{t("step3")}</li>
            </ol>
          </div>
          <p role="status" className="text-sm text-muted">
            {t("waiting")}
          </p>
          {/* only where a second device makes sense: a phone opens Telegram itself */}
          <div className="hidden space-y-2 md:block">
            <h3 className="font-semibold text-text">{t("qrTitle")}</h3>
            <p className="text-sm text-muted">{t("qrBody")}</p>
            <QrCode value={link.url} label={t("qrLabel")} />
          </div>
        </>
      ) : (
        <Button size="lg" disabled>
          {t("open")}
        </Button>
      )}
    </div>
  );
}

function Connected({
  state,
  onUpdates,
  onDisconnect,
}: {
  state: TelegramState;
  onUpdates: (on: boolean) => Promise<void>;
  onDisconnect: () => Promise<void>;
}) {
  const t = useTranslations("me.telegram");
  const [pending, setPending] = useState(false);
  const [asking, setAsking] = useState(false);
  const name = state.username ? `@${state.username}` : state.name;

  async function run(action: () => Promise<void>) {
    setPending(true);
    await action();
    setPending(false);
  }

  return (
    <div className="space-y-5">
      <div role="status" className="flex flex-wrap items-center gap-2">
        <Badge variant="success">{name ? t("connectedAs", { name }) : t("connected")}</Badge>
        {state.phone === "verified" ? <Badge variant="success">{t("phoneVerified")}</Badge> : null}
      </div>
      {state.phone === "not_shared" ? <p className="text-text">{t("phoneNotShared")}</p> : null}
      {state.phone === "mismatch" ? (
        <Alert
          variant="warning"
          action={
            <Link href="/me" prefetch={false}>
              {t("changePhone")}
            </Link>
          }
        >
          {t("phoneMismatch")}
        </Alert>
      ) : null}
      {state.blocked ? (
        <Alert variant="warning" title={t("blockedTitle")}>
          {t("blockedBody")}
        </Alert>
      ) : null}
      <Switch
        checked={state.updates ?? false}
        disabled={pending}
        onChange={(event) => {
          const on = event.target.checked;
          void run(() => onUpdates(on));
        }}
        label={t("updates")}
        hint={t("updatesHint")}
      />
      {asking ? (
        <div className="space-y-4 rounded-lg border border-border bg-surface-2 p-4">
          <p className="text-text">{t("disconnectBody")}</p>
          <div className="flex flex-wrap gap-3">
            <Button disabled={pending} onClick={() => void run(onDisconnect)}>
              {t("disconnectConfirm")}
            </Button>
            <Button variant="outline" disabled={pending} onClick={() => setAsking(false)}>
              {t("cancel")}
            </Button>
          </div>
        </div>
      ) : (
        <Button variant="outline" onClick={() => setAsking(true)}>
          {t("disconnect")}
        </Button>
      )}
    </div>
  );
}
