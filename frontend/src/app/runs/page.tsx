"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { RunList } from "@/components/RunList";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { LoadingScreen } from "@/components/LoadingScreen";
import { apiClient, ApiError } from "@/lib/api";
import type { RunSummary } from "@/lib/types";

export default function RunsDashboardPage() {
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .listRuns()
      .then((items) => {
        if (active) setRuns(items);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof ApiError ? err.message : "Failed to load runs");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[var(--accent)]">
            Live Operations
          </p>
          <h1 className="mt-1 font-display text-3xl font-normal text-[var(--text-primary)]">
            Execution Runs
          </h1>
          <p className="mt-1 text-sm text-[var(--text-secondary)]">
            Track analysis, sandbox verification, and hash-bound approval status.
          </p>
        </div>
        <Link href="/repos" className="btn-primary px-5 py-2.5 text-sm">
          New Run
        </Link>
      </div>

      {loading && (
        <LoadingScreen
          title="Loading execution runs"
          subtitle="Fetching recent analysis, verification, and Pull Request history."
        />
      )}
      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {!loading && !error && runs.length === 0 && (
        <EmptyState
          title="No runs yet"
          description="Pick an authorized repository to start your first RepoPilot run."
          actionHref="/repos"
          actionLabel="Pick Repository"
        />
      )}
      {!loading && runs.length > 0 && <RunList runs={runs} />}
    </div>
  );
}
