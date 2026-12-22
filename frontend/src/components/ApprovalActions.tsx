"use client";

import type { ReviewPackage } from "@/lib/types";

export interface ApprovePayload {
  base: string;
  tree: string;
  plan_hash: string;
  report_hash: string;
  request_id: string;
}

export interface RejectPayload {
  request_id: string;
}

interface ApprovalActionsProps {
  review: ReviewPackage;
  disabled?: boolean;
  submitting?: boolean;
  showChangesForm?: boolean;
  onApprove: (payload: ApprovePayload) => void | Promise<void>;
  onToggleChanges: () => void;
  onReject: (payload: RejectPayload) => void | Promise<void>;
}

function makeRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `req-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function ApprovalActions({
  review,
  disabled = false,
  submitting = false,
  showChangesForm = false,
  onApprove,
  onToggleChanges,
  onReject,
}: ApprovalActionsProps) {
  const isDisabled = disabled || submitting;

  const handleApprove = () => {
    void onApprove({
      base: review.base,
      tree: review.tree,
      plan_hash: review.plan_hash,
      report_hash: review.report_hash,
      request_id: makeRequestId(),
    });
  };

  const handleReject = () => {
    void onReject({ request_id: makeRequestId() });
  };

  return (
    <section className="panel p-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
            Approval Decision
          </h2>
          <p className="text-xs text-[var(--text-muted)]">
            Approving commits and opens a Pull Request only for tree{" "}
            <span className="font-mono text-[var(--text-secondary)]">
              {review.tree.slice(0, 10)}
            </span>
            .
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            disabled={isDisabled}
            onClick={handleApprove}
            className="btn-primary px-4 py-2 text-xs disabled:cursor-not-allowed disabled:opacity-30"
          >
            {submitting ? "Submitting..." : "Approve & Open PR"}
          </button>

          <button
            type="button"
            disabled={isDisabled}
            onClick={onToggleChanges}
            className="btn-secondary px-3.5 py-2 text-xs disabled:cursor-not-allowed disabled:opacity-30"
          >
            {showChangesForm ? "Cancel Changes" : "Request Changes"}
          </button>

          <button
            type="button"
            disabled={isDisabled}
            onClick={handleReject}
            className="rounded-[12px] border border-[#A8441C]/40 bg-[#A8441C]/10 px-3.5 py-2 text-xs font-semibold text-[#A8441C] transition hover:bg-[#A8441C]/20 disabled:cursor-not-allowed disabled:opacity-30"
          >
            Reject
          </button>
        </div>
      </div>
    </section>
  );
}
