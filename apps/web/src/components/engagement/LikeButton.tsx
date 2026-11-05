"use client";

import { Heart } from "lucide-react";
import { useLocale } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "@/i18n/navigation";
import { type EngagementKind, fetchSummary, session, setLiked } from "@/lib/engagement/api";
import { type EngagementLabels, fill } from "./labels";

const PENDING = "moc-pending-like";

/**
 * Like (FR-001 to FR-005). The server decides whether a number exists: `like_count` is null below the
 * threshold. A Visitor goes to sign-in and comes back with it applied; the wish waits in sessionStorage,
 * not in the URL, so a link can't make someone like something (as SaveButton, 005 research R13).
 */
export function LikeButton({
  kind,
  itemKey,
  labels,
  tone = "page",
}: {
  kind: EngagementKind;
  itemKey: string;
  labels: EngagementLabels;
  tone?: "page" | "video";
}) {
  const locale = useLocale();
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [signedIn, setSignedIn] = useState(false);
  const [liked, setLikedState] = useState(false);
  const [count, setCount] = useState<number | null>(null);
  const [failed, setFailed] = useState(false);
  // Quick presses: only one request at a time, and the last press wins.
  const wanted = useRef(false);
  const sending = useRef(false);

  async function send() {
    if (sending.current) return;
    sending.current = true;
    let sent: boolean;
    let result: Awaited<ReturnType<typeof setLiked>>;
    do {
      sent = wanted.current;
      result = await setLiked(kind, itemKey, sent);
    } while (result && sent !== wanted.current);
    sending.current = false;
    if (result) {
      setLikedState(result.liked);
      setCount(result.like_count);
    } else {
      wanted.current = !sent;
      setLikedState(!sent);
      setFailed(true);
    }
  }

  useEffect(() => {
    let alive = true;
    const start = () => {
      void Promise.all([session(), fetchSummary(kind, itemKey)]).then(([user, summary]) => {
        if (!alive) return;
        setSignedIn(Boolean(user));
        setReady(true);
        if (summary) {
          setCount(summary.like_count);
          setLikedState(summary.liked);
          wanted.current = summary.liked;
        }
        if (!user) return;
        try {
          if (sessionStorage.getItem(PENDING) !== `${kind}:${itemKey}`) return;
          sessionStorage.removeItem(PENDING);
        } catch {
          return;
        }
        wanted.current = true;
        setLikedState(true);
        void send();
      });
    };
    // Never competes with the page's first paint (plan: LCP).
    if ("requestIdleCallback" in window) {
      const id = window.requestIdleCallback(start, { timeout: 2000 });
      return () => {
        alive = false;
        window.cancelIdleCallback(id);
      };
    }
    const id = setTimeout(start, 200);
    return () => {
      alive = false;
      clearTimeout(id);
    };
    // `send` only reads refs and stable setters
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kind, itemKey]);

  function press() {
    setFailed(false);
    if (!signedIn) {
      try {
        sessionStorage.setItem(PENDING, `${kind}:${itemKey}`);
      } catch {
        // storage unavailable: they sign in, and press Like again
      }
      // the browser's path keeps the language prefix: the return trip stays in Hindi
      router.push(`/auth/login?next=${encodeURIComponent(window.location.pathname)}`);
      return;
    }
    wanted.current = !wanted.current;
    setLikedState(wanted.current);
    void send();
  }

  const colours = tone === "video" ? "border-on-video text-on-video" : "border-border text-text hover:bg-surface-2";
  return (
    <span className="inline-flex flex-col items-start gap-1">
      <button
        type="button"
        aria-pressed={liked}
        disabled={!ready}
        onClick={press}
        data-testid={`like-${kind}`}
        className={`inline-flex min-h-11 min-w-28 items-center justify-center gap-2 rounded-md border px-4 py-2 text-sm font-semibold disabled:opacity-60 ${colours}`}
      >
        <Heart aria-hidden="true" className={`size-4 ${liked ? "fill-current" : ""}`} />
        {liked ? labels.liked : labels.like}
        {count !== null && (
          <span data-testid="like-count" className="tabular-nums">
            <span aria-hidden="true">{new Intl.NumberFormat(locale, { notation: "compact" }).format(count)}</span>
            <span className="sr-only">{fill(labels.likeCount, { count })}</span>
          </span>
        )}
      </button>
      {failed && (
        <span role="alert" className="text-sm text-danger">
          {labels.likeFailed}
        </span>
      )}
    </span>
  );
}
