"use client";

import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import { statusBadgeClasses } from "@/lib/theme";
import type { RunEventItem } from "@/lib/types";

interface LiveProgressProps {
  runId: string;
  runStatus: string;
  onEvent?: (event: RunEventItem) => void;
}

const TERMINAL_STATUSES = new Set([
  "completed",
  "failed",
  "rejected",
  "cancelled",
  "pr_created",
]);

export function LiveProgress({
  runId,
  runStatus,
  onEvent,
}: LiveProgressProps) {
  const [events, setEvents] = useState<RunEventItem[]>([]);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    if (TERMINAL_STATUSES.has(runStatus)) {
      setConnected(false);
      return;
    }

    if (typeof EventSource === "undefined") {
      return;
    }

    const source = new EventSource(apiClient.eventsUrl(runId), {
      withCredentials: true,
    });

    source.onopen = () => setConnected(true);

    source.onmessage = (msg) => {
      try {
        const parsed = JSON.parse(msg.data) as RunEventItem;
        setEvents((prev) => [...prev, parsed]);
        onEvent?.(parsed);
      } catch {
        // Ignore malformed SSE heartbeats
      }
    };

    source.onerror = () => {
      setConnected(false);
    };

    return () => {
      source.close();
      setConnected(false);
    };
  }, [runId, runStatus, onEvent]);

  return (
    <section className="panel p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
            Live Progress
          </h2>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-medium ${statusBadgeClasses(runStatus)}`}
          >
            {runStatus}
          </span>
        </div>
        <span className="text-xs text-[var(--text-muted)]">
          {connected ? "Stream connected" : "Stream idle"}
        </span>
      </div>

      {events.length === 0 ? (
        <p className="text-sm text-[var(--text-muted)]">
          Waiting for run events...
        </p>
      ) : (
        <ol className="space-y-2">
          {events.map((ev, idx) => (
            <li
              key={`${ev.id ?? ev.created_at ?? idx}`}
              className="flex items-start justify-between gap-3 rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-2 text-xs"
            >
              <div className="space-y-0.5">
                <span className="font-mono font-medium text-[var(--text-primary)]">
                  {ev.event_type}
                </span>
                {ev.detail && (
                  <p className="text-[var(--text-secondary)]">{ev.detail}</p>
                )}
              </div>
              {ev.created_at && (
                <span className="shrink-0 font-mono text-[var(--text-muted)]">
                  {new Date(ev.created_at).toLocaleTimeString()}
                </span>
              )}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
