"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { apiClient, ApiError } from "@/lib/api";
import type { RepositoryItem } from "@/lib/types";
import { ErrorBanner } from "@/components/ErrorBanner";

export function NewRunForm({ repository }: { repository: RepositoryItem }) {
  const router = useRouter();
  const [testCommand, setTestCommand] = useState("pytest -q");
  const [image, setImage] = useState("repopilot-sandbox:latest");
  const [workspace, setWorkspace] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!testCommand.trim()) {
      setError("A verification command is required.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const run = await apiClient.createRun({
        repository_id: repository.id,
        checks: { tests: testCommand.trim() },
        image: image.trim(),
        workspace: workspace.trim(),
      });
      router.push(`/runs/${run.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to start run");
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="panel space-y-5 p-6">
      <div>
        <h2 className="text-xl font-normal text-[var(--text-primary)]">
          Start Run on {repository.full_name}
        </h2>
        <p className="mt-1 text-xs text-[var(--text-secondary)]">
          Verification commands run in a network-disabled sandbox copy.
        </p>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      <div>
        <label className="block text-xs font-semibold text-[var(--text-primary)]" htmlFor="test-cmd">
          Verification Command
        </label>
        <input
          id="test-cmd"
          type="text"
          value={testCommand}
          onChange={(e) => setTestCommand(e.target.value)}
          className="mt-1.5 w-full rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-3 py-2 font-mono text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
        />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div>
          <label className="block text-xs font-semibold text-[var(--text-primary)]" htmlFor="sandbox-img">
            Sandbox Docker Image
          </label>
          <input
            id="sandbox-img"
            type="text"
            value={image}
            onChange={(e) => setImage(e.target.value)}
            className="mt-1.5 w-full rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-3 py-2 font-mono text-xs text-[var(--text-primary)] focus:border-[var(--accent)] focus:outline-none"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-[var(--text-primary)]" htmlFor="ws-path">
            Local Clone Path (optional)
          </label>
          <input
            id="ws-path"
            type="text"
            value={workspace}
            onChange={(e) => setWorkspace(e.target.value)}
            placeholder="/path/to/clean-clone"
            className="mt-1.5 w-full rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-3 py-2 font-mono text-xs text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="btn-primary px-5 py-2.5 text-sm disabled:opacity-30"
      >
        {submitting ? "Starting Run..." : "Start Analysis & Repair"}
      </button>
    </form>
  );
}
