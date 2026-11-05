"use client";

import { useState } from "react";
import {
  type CommentData,
  deleteComment,
  editComment,
  type EngagementKind,
  fetchReplies,
  postComment,
  type Problem,
} from "@/lib/engagement/api";
import { CommentForm } from "./CommentForm";
import { type EngagementLabels, fill } from "./labels";
import { ModeratorMenu } from "./ModeratorMenu";
import { relativeDate } from "./relative-date";
import { ReportButton } from "./ReportDialog";

/** The problem a person can act on, in their language. */
export function problemMessage(problem: Problem, labels: EngagementLabels): string {
  if (problem.status === 429) return labels.tooFast;
  if (problem.code === "parent_unavailable") return labels.parentGone;
  if (problem.code === "comments_closed") return labels.commentsClosed;
  return labels.postFailed;
}

const BADGE = "rounded-full bg-surface-2 px-2 py-0.5 text-xs font-semibold text-text";
const ACTION =
  "min-h-11 min-w-11 px-2 text-sm font-semibold text-muted hover:text-text underline-offset-2 hover:underline";

/** One comment or reply. Every control comes from what the API says this viewer may do. */
export function CommentItem({
  kind,
  itemKey,
  comment,
  labels,
  locale,
  open,
  signedIn,
  highlighted,
  linked,
  onChange,
  onRemove,
  onReply,
}: {
  kind: EngagementKind;
  itemKey: string;
  comment: CommentData;
  labels: EngagementLabels;
  locale: string;
  open: boolean;
  signedIn: boolean;
  highlighted: boolean;
  linked: number | null;
  onChange: (comment: CommentData) => void;
  onRemove: (id: number, placeholder: "placeholder_deleted" | "placeholder_removed") => void;
  onReply: (comment: CommentData) => void;
}) {
  const [mode, setMode] = useState<"read" | "edit" | "reply">("read");
  const [problem, setProblem] = useState<string | null>(null);
  const [extra, setExtra] = useState<CommentData[]>([]);
  const [cursor, setCursor] = useState<string | null | undefined>(undefined);
  const placeholder = comment.status.startsWith("placeholder");
  const replies = [...comment.replies, ...extra.filter((reply) => !comment.replies.some((r) => r.id === reply.id))];
  const remaining = comment.reply_count - replies.length;
  const name = comment.author?.name ?? labels.learner;

  async function remove() {
    if (!window.confirm(labels.confirmDelete)) return;
    setProblem(null);
    if (await deleteComment(comment.id)) onRemove(comment.id, "placeholder_deleted");
    else setProblem(labels.actionFailed);
  }

  async function saveEdit(text: string): Promise<string | null> {
    const result = await editComment(comment.id, text);
    if ("problem" in result)
      return result.problem.code === "edit_window_over" ? labels.actionFailed : labels.postFailed;
    onChange(result.comment);
    setMode("read");
    return null;
  }

  async function reply(text: string): Promise<string | null> {
    const result = await postComment(kind, itemKey, text, comment.id);
    if ("problem" in result) return problemMessage(result.problem, labels);
    onReply(result.comment);
    setMode("read");
    return null;
  }

  async function moreReplies() {
    const page = await fetchReplies(comment.id, cursor ?? undefined);
    if (!page) {
      setProblem(labels.actionFailed);
      return;
    }
    setExtra((list) => [...list, ...page.results.filter((item) => !list.some((known) => known.id === item.id))]);
    setCursor(page.next ?? null);
  }

  return (
    <article
      id={`comment-${comment.id}`}
      data-testid="comment"
      className={`scroll-mt-20 rounded-md ${highlighted ? "bg-surface-2 p-3" : ""}`}
    >
      {placeholder ? (
        <p className="text-sm text-muted italic">
          {comment.status === "placeholder_removed" ? labels.removedPlaceholder : labels.deletedPlaceholder}
        </p>
      ) : (
        <>
          <header className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
            <span
              aria-hidden="true"
              className="flex size-8 items-center justify-center rounded-full bg-surface-2 font-semibold text-text"
            >
              {Array.from(name)[0]}
            </span>
            <span className="font-semibold text-text">{name}</span>
            {comment.author?.is_instructor && <span className={BADGE}>{labels.instructorBadge}</span>}
            <time dateTime={comment.created_at} className="text-muted">
              {relativeDate(comment.created_at, locale)}
            </time>
            {comment.edited && <span className="text-muted">· {labels.edited}</span>}
            {comment.is_pinned && <span className={BADGE}>{labels.pinned}</span>}
            {comment.is_instructor_answer && <span className={BADGE}>{labels.instructorAnswer}</span>}
          </header>
          {mode === "edit" ? (
            <div className="mt-2">
              <CommentForm
                labels={labels}
                label={labels.edit}
                placeholder={labels.placeholder}
                submitLabel={labels.save}
                initial={comment.text ?? ""}
                focusOnOpen
                onCancel={() => setMode("read")}
                onSubmit={saveEdit}
              />
            </div>
          ) : (
            <p dir="auto" data-testid="comment-text" className="mt-2 break-words whitespace-pre-wrap text-text">
              {comment.text}
            </p>
          )}
          {comment.status === "held" && <p className="mt-1 text-sm text-muted">{labels.awaitingReview}</p>}
          {comment.status === "hidden" && <p className="mt-1 text-sm text-muted">{labels.removedNotice}</p>}
          {mode === "read" && (
            <div className="mt-1 flex flex-wrap items-center gap-1">
              {open && signedIn && comment.status === "visible" && (
                <button type="button" className={ACTION} onClick={() => setMode("reply")}>
                  {labels.reply}
                </button>
              )}
              {comment.viewer.can_edit && (
                <button type="button" className={ACTION} onClick={() => setMode("edit")}>
                  {labels.edit}
                </button>
              )}
              {comment.viewer.can_delete && (
                <button type="button" className={ACTION} onClick={() => void remove()}>
                  {labels.delete}
                </button>
              )}
              {(comment.viewer.can_report || comment.viewer.reported) && (
                <ReportButton
                  commentId={comment.id}
                  reported={comment.viewer.reported}
                  labels={labels}
                  actionClass={ACTION}
                />
              )}
              {comment.viewer.can_moderate && (
                <ModeratorMenu
                  comment={comment}
                  labels={labels}
                  onChange={onChange}
                  onHidden={() => onRemove(comment.id, "placeholder_removed")}
                />
              )}
            </div>
          )}
        </>
      )}
      {problem && (
        <p role="alert" className="mt-1 text-sm text-danger">
          {problem}
        </p>
      )}
      {mode === "reply" && (
        <div className="ms-6 mt-2">
          <CommentForm
            labels={labels}
            label={labels.reply}
            placeholder={labels.replyPlaceholder}
            submitLabel={labels.post}
            focusOnOpen
            onCancel={() => setMode("read")}
            onSubmit={reply}
          />
        </div>
      )}
      {comment.parent === null && replies.length > 0 && (
        <ul className="ms-6 mt-4 space-y-4 border-s border-border ps-4">
          {replies.map((item) => (
            <li key={item.id}>
              <CommentItem
                kind={kind}
                itemKey={itemKey}
                comment={item}
                labels={labels}
                locale={locale}
                open={open}
                signedIn={signedIn}
                highlighted={linked === item.id}
                linked={linked}
                onChange={onChange}
                onRemove={(id, keep) => {
                  setExtra((list) => list.filter((known) => known.id !== id));
                  onRemove(id, keep);
                }}
                onReply={onReply}
              />
            </li>
          ))}
        </ul>
      )}
      {comment.parent === null && remaining > 0 && cursor !== null && (
        <button type="button" className={`${ACTION} ms-6 mt-2`} onClick={() => void moreReplies()}>
          {fill(labels.moreReplies, { count: remaining })}
        </button>
      )}
    </article>
  );
}
