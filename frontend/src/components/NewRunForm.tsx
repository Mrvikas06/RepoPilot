"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { apiClient, ApiError } from "@/lib/api";
import type { RepositoryItem } from "@/lib/types";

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
    <form onSubmit={handleSubmit} className="panel space-y-4 p-6">
      <div>
        <h2 className="text-base font-semibold text-slate-100">
          Start Run on {repository.full_name}
        </h2>
        <p className="mt-1 text-xs text-slate-400">
          Verification commands run in a network-disabled sandbox copy.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-300"
        >
          {error}
        </div>
      )}

      <div>
        <label className="block text-xs font-medium text-slate-300" htmlFor="test-cmd">
          Verification Command
        </label>
        <input
          id="test-cmd"
          type="text"
          value={testCommand}
          onChange={(e) => setTestCommand(e.target.value)}
          className="mt-1 w-full rounded-md border border-slate-700 bg-[#0b0f17] px-3 py-2 font-mono text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
        />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div>
          <label className="block text-xs font-medium text-slate-300" htmlFor="sandbox-img">
            Sandbox Docker Image
          </label>
          <input
            id="sandbox-img"
            type="text"
            value={image}
            onChange={(e) => setImage(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-700 bg-[#0b0f17] px-3 py-2 font-mono text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-300" htmlFor="ws-path">
            Local Clone Path (optional)
          </label>
          <input
            id="ws-path"
            type="text"
            value={workspace}
            onChange={(e) => setWorkspace(e.target.value)}
            placeholder="/path/to/clean-clone"
            className="mt-1 w-full rounded-md border border-slate-700 bg-[#0b0f17] px-3 py-2 font-mono text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
          />
        </div>
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 disabled:opacity-50"
      >
        {submitting ? "Starting Run..." : "Start Analysis & Repair"}
      </button>
    </form>
  );
}
