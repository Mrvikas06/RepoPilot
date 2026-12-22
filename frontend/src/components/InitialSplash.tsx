"use client";

import { useEffect, useState } from "react";

const BOOT_STEPS = [
  "Mounting untrusted <repo> boundary",
  "Arming --network=none sandbox",
  "Running 5-agent verification pipeline",
  "Binding SHA-256 approval gate",
];

const AGENT_NODES = ["Analyst", "Auditor", "Planner", "Engineer", "Reviewer"];

export function InitialSplash() {
  const [phase, setPhase] = useState<"active" | "exiting" | "hidden">("active");
  const [percent, setPercent] = useState(0);

  useEffect(() => {
    const started = performance.now();
    const duration = 2600;
    let rafId = 0;
    let exitTimer: ReturnType<typeof setTimeout> | undefined;

    const tick = (now: number) => {
      const elapsed = now - started;
      const pct = Math.min(100, Math.round((elapsed / duration) * 100));
      setPercent(pct);
      if (elapsed < duration) {
        rafId = requestAnimationFrame(tick);
      } else {
        setPhase("exiting");
        exitTimer = setTimeout(() => setPhase("hidden"), 500);
      }
    };

    rafId = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(rafId);
      if (exitTimer) clearTimeout(exitTimer);
    };
  }, []);

  if (phase === "hidden") return null;

  const stepIndex = Math.min(
    BOOT_STEPS.length - 1,
    Math.floor((percent / 100) * BOOT_STEPS.length),
  );
  const activeAgents = Math.ceil((percent / 100) * AGENT_NODES.length);
  const circumference = 2 * Math.PI * 52;
  const strokeOffset = circumference * (1 - percent / 100);

  return (
    <div
      role="dialog"
      aria-label="RepoPilot AI startup splash"
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center overflow-hidden bg-[#242320] px-6 text-[#F7F1E3] transition-all duration-500 ${
        phase === "exiting"
          ? "pointer-events-none -translate-y-4 opacity-0"
          : "opacity-100"
      }`}
    >
      {/* Warm radial glow + subtle grid backdrop */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(55%_45%_at_50%_42%,rgba(168,68,28,0.28),transparent_70%)]"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-15"
        style={{
          backgroundImage:
            "linear-gradient(to right, rgba(246, 235, 200, 0.14) 1px, transparent 1px), linear-gradient(to bottom, rgba(246, 235, 200, 0.14) 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
      />

      <div className="relative z-10 flex max-w-lg flex-col items-center text-center space-y-6">
        {/* Centered Triple-Ring Progress Gauge */}
        <div className="relative flex h-36 w-36 items-center justify-center">
          <svg
            viewBox="0 0 120 120"
            className="absolute inset-0 h-full w-full animate-orbit-slow"
            aria-hidden="true"
          >
            <circle
              cx="60"
              cy="60"
              r="56"
              fill="none"
              stroke="#C2B8A2"
              strokeOpacity="0.22"
              strokeWidth="1"
              strokeDasharray="4 6"
            />
            <circle cx="60" cy="4" r="3.5" fill="#A8441C" />
            <circle cx="116" cy="60" r="2.5" fill="#F6EBC8" />
          </svg>

          <svg
            viewBox="0 0 120 120"
            className="absolute inset-0 h-full w-full -rotate-90"
            aria-hidden="true"
          >
            <circle
              cx="60"
              cy="60"
              r="52"
              fill="none"
              stroke="#3A3631"
              strokeWidth="3"
            />
            <circle
              cx="60"
              cy="60"
              r="52"
              fill="none"
              stroke="url(#splashGrad)"
              strokeWidth="3.5"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={strokeOffset}
            />
            <defs>
              <linearGradient id="splashGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#A8441C" />
                <stop offset="100%" stopColor="#F6EBC8" />
              </linearGradient>
            </defs>
          </svg>

          <div className="absolute inset-5 rounded-full border border-dashed border-[#F0A27C]/35 animate-orbit-reverse" />

          <div className="relative flex h-20 w-20 flex-col items-center justify-center rounded-full border border-[#C2B8A2]/30 bg-[#1B1A17] shadow-[0_0_24px_rgba(168,68,28,0.35)]">
            <span className="font-mono text-lg font-semibold tracking-tight text-[#F6EBC8]">
              {percent}%
            </span>
            <span className="font-mono text-[9px] uppercase tracking-widest text-[#F0A27C]">
              Ready
            </span>
          </div>
        </div>

        <div className="space-y-2">
          <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-[#F0A27C]">
            RepoPilot AI
          </p>
          <h2 className="font-display text-3xl sm:text-4xl font-normal text-[#FDF9EE]">
            Isolated Engineering Workbench
          </h2>
          <p className="font-mono text-xs text-[#C2B8A2]">
            {BOOT_STEPS[stepIndex]}
          </p>
        </div>

        {/* Sequential 5-Agent Activation Pills */}
        <div className="flex flex-wrap items-center justify-center gap-2">
          {AGENT_NODES.map((agent, idx) => {
            const lit = idx < activeAgents;
            return (
              <span
                key={agent}
                className={`rounded-full border px-3 py-1 font-mono text-[10px] uppercase tracking-wider transition-all duration-300 ${
                  lit
                    ? "border-[#A8441C] bg-[#A8441C]/25 text-[#F6EBC8] shadow-[0_0_12px_rgba(168,68,28,0.35)]"
                    : "border-[#3A3631] bg-[#2D2827]/70 text-[#A39F9D]"
                }`}
              >
                {agent}
              </span>
            );
          })}
        </div>

        <button
          type="button"
          onClick={() => setPhase("hidden")}
          className="rounded-full border border-[#C2B8A2]/30 bg-[#2D2827] px-4 py-1.5 font-mono text-[11px] uppercase tracking-widest text-[#F6EBC8] transition hover:border-[#A8441C] hover:-translate-y-0.5"
        >
          Skip Intro
        </button>
      </div>
    </div>
  );
}
