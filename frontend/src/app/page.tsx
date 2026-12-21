"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { RunList } from "@/components/RunList";
import { EmptyState } from "@/components/EmptyState";
import { apiClient, ApiError } from "@/lib/api";
import type { RunSummary } from "@/lib/types";

export default function DashboardPage() {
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
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-slate-100">Execution Runs</h1>
          <p className="mt-1 text-sm text-slate-400">
            Track analysis, sandbox verification, and approval status across repositories.
          </p>
        </div>
        <Link
          href="/repos"
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500"
        >
          New Run
        </Link>
      </div>

      {loading && <p className="text-sm text-slate-400">Loading runs...</p>}
      {error && (
        <div
          role="alert"
          className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300"
        >
          {error}
        </div>
      )}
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
