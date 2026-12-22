"use client";

import { useState } from "react";
import { apiClient, ApiError } from "@/lib/api";
import { ErrorBanner } from "@/components/ErrorBanner";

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
    <div className="flex min-h-[70vh] items-center justify-center px-4">
      <div className="panel w-full max-w-md border-2 border-[var(--text-primary)] p-8">
        <p className="font-mono text-xs uppercase tracking-[0.14em] text-[var(--accent)]">
          RepoPilot AI
        </p>
        <h1 className="mt-2 text-3xl font-normal text-[var(--text-primary)]">
          Sign in with GitHub
        </h1>
        <p className="mt-3 text-sm text-[var(--text-secondary)]">
          Authorize repository access to analyze defects, run sandboxed verification, and
          approve Pull Requests.
        </p>

        {error && (
          <div className="mt-4">
            <ErrorBanner message={error} onDismiss={() => setError(null)} />
          </div>
        )}

        <button
          type="button"
          onClick={handleGitHubLogin}
          disabled={loading}
          className="btn-primary mt-6 w-full px-5 py-3 text-sm disabled:opacity-30"
        >
          {loading ? "Redirecting to GitHub..." : "Continue with GitHub"}
        </button>
      </div>
    </div>
  );
}
