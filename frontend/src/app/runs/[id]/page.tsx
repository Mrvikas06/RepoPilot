"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { apiClient, ApiError } from "@/lib/api";
import { parseUnifiedDiff } from "@/lib/diff";
import { statusBadgeClasses } from "@/lib/theme";
import type { ReviewPackage, RunDetail, RunEventItem } from "@/lib/types";
import { LiveProgress } from "@/components/LiveProgress";
import { FindingsReport } from "@/components/FindingsReport";
import { ChangedFileTree } from "@/components/ChangedFileTree";
import { SplitDiffView } from "@/components/SplitDiffView";
import { GateResultsPanel } from "@/components/GateResultsPanel";
import { ReviewerPanel } from "@/components/ReviewerPanel";
import { CommitPlanPreview } from "@/components/CommitPlanPreview";
import {
  ApprovalActions,
  type ApprovePayload,
  type RejectPayload,
} from "@/components/ApprovalActions";
import {
  ChangeRequestForm,
  type ChangeRequestPayload,
} from "@/components/ChangeRequestForm";
import { PullRequestBanner } from "@/components/PullRequestBanner";
import { ErrorBanner } from "@/components/ErrorBanner";

export default function RunDetailPage() {
  const params = useParams<{ id: string }>();
  const runId = params.id;

  const [run, setRun] = useState<RunDetail | null>(null);
  const [review, setReview] = useState<ReviewPackage | null>(null);
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [showChangesForm, setShowChangesForm] = useState(false);

  const parsedFiles = useMemo(
    () => (review ? parseUnifiedDiff(review.diff) : []),
    [review],
  );

  useEffect(() => {
    if (parsedFiles.length > 0 && !selectedFile) {
      setSelectedFile(parsedFiles[0].path);
    }
  }, [parsedFiles, selectedFile]);

  const loadRun = useCallback(async () => {
    try {
      const detail = await apiClient.getRun(runId);
      setRun(detail);
      setError(null);
      try {
        const pkg = await apiClient.getRunReview(runId);
        setReview(pkg);
      } catch (err) {
        if (!(err instanceof ApiError && (err.status === 404 || err.status === 409))) {
          // Review package may not be ready yet
        }
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load run details",
      );
    } finally {
      setLoading(false);
    }
  }, [runId]);

  useEffect(() => {
    void loadRun();
  }, [loadRun]);

  const handleLiveEvent = useCallback(
    (ev: RunEventItem) => {
      if (
        ev.event_type === "awaiting_approval" ||
        ev.event_type === "completed" ||
        ev.event_type === "failed" ||
        ev.event_type === "pr_created" ||
        ev.status === "awaiting_approval"
      ) {
        void loadRun();
      }
    },
    [loadRun],
  );

  const handleApprove = async (payload: ApprovePayload) => {
    if (!run) return;
    setSubmitting(true);
    try {
      await apiClient.approveRun(run.id, payload);
      await loadRun();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to approve run");
    } finally {
      setSubmitting(false);
    }
  };

  const handleReject = async (payload: RejectPayload) => {
    if (!run) return;
    setSubmitting(true);
    try {
      await apiClient.rejectRun(run.id, payload);
      await loadRun();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reject run");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRequestChanges = async (payload: ChangeRequestPayload) => {
    if (!run) return;
    setSubmitting(true);
    try {
      await apiClient.requestChanges(run.id, payload);
      setShowChangesForm(false);
      await loadRun();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to request changes",
      );
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="panel p-6 text-sm text-[var(--text-secondary)]">
        Loading run {runId}...
      </div>
    );
  }

  if (error && !run) {
    return (
      <div className="panel p-6 space-y-3">
        <ErrorBanner message={error} onRetry={() => void loadRun()} />
        <Link
          href="/"
          className="inline-block text-xs text-[var(--accent)] hover:underline"
        >
          Back to dashboard
        </Link>
      </div>
    );
  }

  if (!run) {
    return (
      <div className="panel p-6 space-y-3">
        <ErrorBanner message="Run not found" />
        <Link
          href="/"
          className="inline-block text-xs text-[var(--accent)] hover:underline"
        >
          Back to dashboard
        </Link>
      </div>
    );
  }

  const activeFile = useMemo(
    () => parsedFiles.find((f) => f.path === selectedFile) ?? null,
    [parsedFiles, selectedFile],
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-semibold text-[var(--text-primary)]">
              Run <span className="font-mono">{run.id.slice(0, 8)}</span>
            </h1>
            <span
              className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusBadgeClasses(run.status)}`}
            >
              {run.status}
            </span>
          </div>
          {run.base_commit && (
            <p className="mt-1 text-xs text-[var(--text-muted)]">
              Base commit:{" "}
              <span className="font-mono text-[var(--text-secondary)]">
                {run.base_commit.slice(0, 12)}
              </span>
            </p>
          )}
        </div>
        <Link
          href="/"
          className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
        >
          All Runs
        </Link>
      </div>

      <PullRequestBanner
        prUrl={run.pr_url}
        prNumber={run.pr_number}
        branchName={run.branch_name}
      />

      {error && (
        <ErrorBanner
          message={error}
          onRetry={() => void loadRun()}
          onDismiss={() => setError(null)}
        />
      )}

      {run.error_message && <ErrorBanner message={run.error_message} />}

      <LiveProgress
        runId={run.id}
        runStatus={run.status}
        onEvent={handleLiveEvent}
      />

      <FindingsReport findings={run.findings} />

      {review && (
        <>
          <div className="grid gap-4 lg:grid-cols-[260px_1fr]">
            <ChangedFileTree
              files={parsedFiles}
              selectedPath={selectedFile}
              onSelect={setSelectedFile}
            />
            <SplitDiffView file={activeFile} />
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <GateResultsPanel
              baseline={review.report.baseline}
              results={review.report.results}
            />
            <ReviewerPanel review={review.report.review} />
          </div>

          <CommitPlanPreview
            commits={review.commits}
            treeHash={review.tree}
            planHash={review.plan_hash}
          />

          <ApprovalActions
            review={review}
            disabled={run.status !== "awaiting_approval"}
            submitting={submitting}
            showChangesForm={showChangesForm}
            onApprove={handleApprove}
            onToggleChanges={() => setShowChangesForm((prev) => !prev)}
            onReject={handleReject}
          />

          {showChangesForm && (
            <ChangeRequestForm
              submitting={submitting}
              onSubmit={handleRequestChanges}
              onCancel={() => setShowChangesForm(false)}
            />
          )}
        </>
      )}
    </div>
  );
}
