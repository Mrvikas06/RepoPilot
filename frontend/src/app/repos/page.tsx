"use client";

import { useEffect, useState } from "react";
import { NewRunForm } from "@/components/NewRunForm";
import { EmptyState } from "@/components/EmptyState";
import { ErrorBanner } from "@/components/ErrorBanner";
import { LoadingScreen } from "@/components/LoadingScreen";
import { apiClient, ApiError } from "@/lib/api";
import type { RepositoryItem } from "@/lib/types";

export default function RepositoriesPage() {
  const [repos, setRepos] = useState<RepositoryItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .listRepositories()
      .then((items) => {
        if (active) {
          setRepos(items);
          if (items.length > 0) setSelectedId(items[0].id);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof ApiError ? err.message : "Failed to load repositories");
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
      <div>
        <h1 className="text-3xl font-normal text-[var(--text-primary)]">Repositories</h1>
        <p className="mt-1 text-sm text-[var(--text-secondary)]">
          Select an authorized GitHub repository to start an analysis and repair run.
        </p>
      </div>

      {loading && (
        <LoadingScreen
          title="Loading repositories"
          subtitle="Checking authorized GitHub App installations."
        />
      )}
      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      {!loading && !error && repos.length === 0 && (
        <EmptyState
          title="No repositories installed yet"
          description="Install the RepoPilot GitHub App on a repository to begin."
        />
      )}

      {!loading && repos.length > 0 && (
        <>
          <div className="grid gap-3 md:grid-cols-2">
            {repos.map((repo) => {
              const selected = repo.id === selectedId;
              return (
                <button
                  key={repo.id}
                  type="button"
                  onClick={() => setSelectedId(repo.id)}
                  className={`panel p-5 text-left transition ${
                    selected
                      ? "border-2 border-[var(--accent)] bg-[var(--bg-elevated)]"
                      : "hover:-translate-y-0.5 hover:border-[var(--text-primary)]"
                  }`}
                >
                  <div className="font-medium text-[var(--text-primary)]">{repo.full_name}</div>
                  <div className="mt-1 text-xs text-[var(--text-muted)]">
                    Default branch: <span className="font-mono">{repo.default_branch}</span> ·
                    Installation #{repo.installation_id}
                  </div>
                </button>
              );
            })}
          </div>
          {repos.find((r) => r.id === selectedId) && (
            <NewRunForm repository={repos.find((r) => r.id === selectedId)!} />
          )}
        </>
      )}
    </div>
  );
}
