"use client";

import { useState, type FormEvent } from "react";

export interface ChangeRequestPayload {
  feedback: string;
  request_id: string;
}

interface ChangeRequestFormProps {
  submitting?: boolean;
  onSubmit: (payload: ChangeRequestPayload) => void | Promise<void>;
  onCancel?: () => void;
}

function makeRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `chg-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function ChangeRequestForm({
  submitting = false,
  onSubmit,
  onCancel,
}: ChangeRequestFormProps) {
  const [feedback, setFeedback] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const trimmed = feedback.trim();
    if (!trimmed) {
      setValidationError("Please describe the changes you want.");
      return;
    }
    setValidationError(null);
    void onSubmit({ feedback: trimmed, request_id: makeRequestId() });
  };

  return (
    <form onSubmit={handleSubmit} className="panel p-5 space-y-3">
      <div className="space-y-1">
        <label
          htmlFor="change-feedback"
          className="block text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]"
        >
          Requested Changes
        </label>
        <p className="text-xs text-[var(--text-muted)]">
          Explain what should be revised before re-running verification.
        </p>
      </div>

      <textarea
        id="change-feedback"
        rows={4}
        value={feedback}
        onChange={(e) => {
          setFeedback(e.target.value);
          if (validationError) setValidationError(null);
        }}
        placeholder="For example: Keep the existing helper signature and add a null check..."
        className="w-full rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-xs text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none"
      />

      {validationError && (
        <p role="alert" className="text-xs text-rose-300">
          {validationError}
        </p>
      )}

      <div className="flex items-center justify-end gap-2">
        {onCancel && (
          <button
            type="button"
            disabled={submitting}
            onClick={onCancel}
            className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
          >
            Cancel
          </button>
        )}
        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-amber-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-amber-400 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {submitting ? "Sending..." : "Submit Change Request"}
        </button>
      </div>
    </form>
  );
}
