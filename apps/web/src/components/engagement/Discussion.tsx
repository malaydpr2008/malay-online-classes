"use client";

import { useLocale } from "next-intl";
import { useCallback, useEffect, useState } from "react";
import { Link } from "@/i18n/navigation";
import {
  type CommentData,
  type EngagementKind,
  fetchComments,
  fetchSummary,
  fetchThread,
  postComment,
  session,
  type Summary,
} from "@/lib/engagement/api";
import { CommentForm } from "./CommentForm";
import { CommentItem, problemMessage } from "./CommentItem";
import { type EngagementLabels, fill } from "./labels";
import { buttonClasses } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/empty-state";
import { DiscussionArt } from "@/components/ui/illustrations";
import { Skeleton } from "@/components/ui/skeleton";

/**
 * The discussion below a course, lesson or masterclass (US2). Loaded on demand by DiscussionLoader. It
 * fetches on its own, so a failure here leaves the page and playback untouched.
 */
export function Discussion({
  kind,
  itemKey,
  labels,
}: {
  kind: EngagementKind;
  itemKey: string;
  labels: EngagementLabels;
}) {
  const locale = useLocale();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [signedIn, setSignedIn] = useState(false);
  const [items, setItems] = useState<CommentData[]>([]);
  const [next, setNext] = useState<string | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
  const [loadingMore, setLoadingMore] = useState(false);
  const [linked, setLinked] = useState<number | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let alive = true;
    const hash = window.location.hash.match(/^#comment-(\d+)$/);
    const target = hash ? Number(hash[1]) : null;
    void Promise.all([
      session(),
      fetchSummary(kind, itemKey),
      fetchComments(kind, itemKey),
      target === null ? Promise.resolve(null) : fetchThread(target),
    ]).then(([user, loadedSummary, page, thread]) => {
      if (!alive) return;
      setSignedIn(Boolean(user));
      setSummary(loadedSummary);
      if (!page) {
        setState("failed");
        return;
      }
      const list = [...(page.pinned ? [page.pinned] : []), ...page.results];
      setItems(thread ? [thread, ...list.filter((item) => item.id !== thread.id)] : list);
      setNext(page.next ?? null);
      setLinked(thread ? target : null);
      setState("ready");
    });
    return () => {
      alive = false;
    };
  }, [kind, itemKey, attempt]);

  useEffect(() => {
    if (linked === null) return;
    document.getElementById(`comment-${linked}`)?.scrollIntoView({ block: "center" });
  }, [linked]);

  const change = useCallback((updated: CommentData) => {
    setItems((list) => {
      const next = list.map((item) =>
        item.id === updated.id
          ? { ...updated, replies: item.replies, reply_count: item.reply_count }
          : {
              ...item,
              // one pin per discussion: the server replaced any earlier one
              is_pinned: updated.is_pinned ? false : item.is_pinned,
              replies: item.replies.map((reply) => (reply.id === updated.id ? updated : reply)),
            },
      );
      return [...next.filter((item) => item.is_pinned), ...next.filter((item) => !item.is_pinned)];
    });
  }, []);

  /** Takes a comment away, leaving a placeholder only while someone's reply needs it. */
  const remove = useCallback((id: number, placeholder: "placeholder_deleted" | "placeholder_removed") => {
    setItems((list) =>
      list.flatMap((item) => {
        if (item.id === id) {
          return item.replies.some((reply) => reply.status === "visible")
            ? [{ ...item, status: placeholder, text: null, author: null, is_pinned: false }]
            : [];
        }
        return [
          {
            ...item,
            replies: item.replies.filter((reply) => reply.id !== id),
            reply_count: item.reply_count - (item.replies.some((reply) => reply.id === id) ? 1 : 0),
          },
        ];
      }),
    );
    setSummary((value) => (value ? { ...value, comment_count: Math.max(0, value.comment_count - 1) } : value));
  }, []);

  const addReply = useCallback((reply: CommentData) => {
    setItems((list) =>
      list.map((item) =>
        item.id === reply.parent && !item.replies.some((known) => known.id === reply.id)
          ? { ...item, replies: [...item.replies, reply], reply_count: item.reply_count + 1 }
          : item,
      ),
    );
    if (reply.status === "visible") {
      setSummary((value) => (value ? { ...value, comment_count: value.comment_count + 1 } : value));
    }
  }, []);

  async function post(text: string): Promise<string | null> {
    const result = await postComment(kind, itemKey, text);
    if ("problem" in result) return problemMessage(result.problem, labels);
    setItems((list) =>
      list.some((item) => item.id === result.comment.id)
        ? list
        : [
            // below a pinned comment, which stays first
            ...list.filter((item) => item.is_pinned),
            result.comment,
            ...list.filter((item) => !item.is_pinned),
          ],
    );
    if (result.comment.status === "visible") {
      setSummary((value) => (value ? { ...value, comment_count: value.comment_count + 1 } : value));
    }
    return null;
  }

  async function loadMore() {
    if (!next || loadingMore) return;
    setLoadingMore(true);
    const page = await fetchComments(kind, itemKey, next);
    setLoadingMore(false);
    if (!page) return;
    setItems((list) => [...list, ...page.results.filter((item) => !list.some((known) => known.id === item.id))]);
    setNext(page.next ?? null);
  }

  const open = summary?.comments_open ?? true;
  return (
    <div data-testid="discussion-loaded">
      <h2 className="text-xl font-semibold text-text">
        {fill(labels.comments, { count: summary?.comment_count ?? 0 })}
      </h2>
      <div className="mt-4">
        {!open ? (
          <p className="text-sm text-muted">{labels.commentsClosed}</p>
        ) : state !== "ready" ? null : signedIn ? (
          <CommentForm
            labels={labels}
            label={labels.yourComment}
            placeholder={labels.placeholder}
            submitLabel={labels.post}
            notice={fill(labels.nameNotice, { name: summary?.your_name ?? labels.learner })}
            onSubmit={post}
          />
        ) : (
          <Link
            href={`/auth/login?next=${encodeURIComponent(window.location.pathname)}`}
            prefetch={false}
            className="inline-flex min-h-11 items-center font-semibold text-text underline"
          >
            {labels.signInToComment}
          </Link>
        )}
      </div>

      {state === "failed" && (
        <p role="alert" className="mt-4 text-sm text-danger">
          {labels.loadFailed}{" "}
          <button
            type="button"
            className="font-semibold underline"
            onClick={() => {
              setState("loading");
              setAttempt((value) => value + 1);
            }}
          >
            {labels.retry}
          </button>
        </p>
      )}
      {state === "loading" && (
        <ul aria-hidden="true" className="mt-6 space-y-6">
          {[0, 1, 2].map((i) => (
            <li key={i} className="flex gap-3">
              <Skeleton shape="circle" className="size-8" />
              <span className="flex flex-1 flex-col gap-2">
                <Skeleton className="w-40" />
                <Skeleton className={i === 1 ? "w-2/3" : "w-full"} />
              </span>
            </li>
          ))}
        </ul>
      )}
      {state === "ready" && items.length === 0 && (
        <EmptyState
          className="mt-6 py-8"
          level={3}
          art={<DiscussionArt className="h-20" />}
          title={labels.commentsEmpty}
        />
      )}

      <ul className="mt-6 space-y-6">
        {items.map((item) => (
          <li key={item.id}>
            <CommentItem
              kind={kind}
              itemKey={itemKey}
              comment={item}
              labels={labels}
              locale={locale}
              open={open}
              signedIn={signedIn}
              highlighted={linked !== null && item.id === linked}
              linked={linked}
              onChange={change}
              onRemove={remove}
              onReply={addReply}
            />
          </li>
        ))}
      </ul>

      {next && (
        <button
          type="button"
          disabled={loadingMore}
          onClick={() => void loadMore()}
          data-testid="comments-more"
          className={buttonClasses({ variant: "outline", className: "mt-6" })}
        >
          {labels.loadMore}
        </button>
      )}
    </div>
  );
}
