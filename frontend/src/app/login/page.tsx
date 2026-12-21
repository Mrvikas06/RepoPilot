"use client";

import { useState } from "react";
import { apiClient, ApiError } from "@/lib/api";

export default function LoginPage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleGitHubLogin() {
    setLoading(true);
    setError(null);
    try {
      const { authorize_url } = await apiClient.getLoginUrl();
      window.location.assign(authorize_url);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to start GitHub login");
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-[75vh] items-center justify-center px-4">
      <div className="panel w-full max-w-md p-8">
        <p className="text-xs font-semibold uppercase tracking-widest text-blue-400">
          RepoPilot AI
        </p>
        <h1 className="mt-2 text-2xl font-semibold text-slate-100">
          Sign in with GitHub
        </h1>
        <p className="mt-2 text-sm text-slate-400">
          Authorize repository access to analyze defects, run sandboxed verification, and
          approve Pull Requests.
        </p>

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300"
          >
            {error}
          </div>
        )}

        <button
          type="button"
          onClick={handleGitHubLogin}
          disabled={loading}
          className="mt-6 w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-blue-500 disabled:opacity-50"
        >
          {loading ? "Redirecting to GitHub..." : "Continue with GitHub"}
        </button>
      </div>
    </div>
  );
}
