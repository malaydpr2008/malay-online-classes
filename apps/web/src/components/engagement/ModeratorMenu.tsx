"use client";

import { useState } from "react";
import { Link } from "@/i18n/navigation";
import { type CommentData, hideComment, setAnswer, setPinned } from "@/lib/engagement/api";
import type { EngagementLabels } from "./labels";

/**
 * Pin, Instructor answer and Hide (FR-024). A native disclosure, shown only when the API says this
 * viewer may moderate this comment. The server re-checks everything, including the staff 2FA policy.
 */
export function ModeratorMenu({
  comment,
  labels,
  onChange,
  onHidden,
}: {
  comment: CommentData;
  labels: EngagementLabels;
  onChange: (comment: CommentData) => void;
  onHidden: () => void;
}) {
  const [needs2fa, setNeeds2fa] = useState(false);
  const [failed, setFailed] = useState(false);
  const button =
    "min-h-11 rounded-md border border-border px-3 py-1 text-sm font-semibold text-text hover:bg-surface-2";

  async function run(action: () => ReturnType<typeof setPinned>) {
    setNeeds2fa(false);
    setFailed(false);
    const result = await action();
    if ("comment" in result) onChange(result.comment);
    else if (result.problem.code === "staff_2fa_required") setNeeds2fa(true);
    else setFailed(true);
  }

  async function hide() {
    setNeeds2fa(false);
    setFailed(false);
    const problem = await hideComment(comment.id);
    if (!problem) onHidden();
    else if (problem.code === "staff_2fa_required") setNeeds2fa(true);
    else setFailed(true);
  }

  return (
    <details data-testid="moderator-menu" className="w-full text-sm">
      <summary className="inline-flex min-h-11 cursor-pointer items-center px-2 font-semibold text-muted hover:text-text">
        {labels.moderate}
      </summary>
      <div className="mt-1 flex flex-wrap gap-2 ps-2">
        {comment.parent === null && (
          <button
            type="button"
            className={button}
            onClick={() => void run(() => setPinned(comment.id, !comment.is_pinned))}
          >
            {comment.is_pinned ? labels.unpin : labels.pin}
          </button>
        )}
        <button
          type="button"
          className={button}
          onClick={() => void run(() => setAnswer(comment.id, !comment.is_instructor_answer))}
        >
          {comment.is_instructor_answer ? labels.unmarkAnswer : labels.markAnswer}
        </button>
        <button type="button" className={button} onClick={() => void hide()}>
          {labels.hide}
        </button>
      </div>
      {needs2fa && (
        <p role="alert" className="mt-2 ps-2 text-danger">
          {labels.verify2fa}{" "}
          <Link
            href={`/auth/login?reauth=mfa&next=${encodeURIComponent(window.location.pathname)}`}
            prefetch={false}
            className="font-semibold underline"
          >
            {labels.verify2faLink}
          </Link>
        </p>
      )}
      {failed && (
        <p role="alert" className="mt-2 ps-2 text-danger">
          {labels.actionFailed}
        </p>
      )}
    </details>
  );
}
