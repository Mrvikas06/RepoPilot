"use client";

import { useEffect, useState } from "react";

const BOOT_STEPS = [
  "Mounting untrusted <repo> boundary",
  "Arming --network=none sandbox",
  "Running 5-agent verification pipeline",
  "Binding SHA-256 approval gate",
];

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

  return (
    <div
      role="dialog"
      aria-label="RepoPilot AI startup splash"
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center bg-[#242320] px-6 text-[#F7F1E3] transition-all duration-500 ${
        phase === "exiting"
          ? "pointer-events-none -translate-y-4 opacity-0"
          : "opacity-100"
      }`}
    >
      <div className="flex max-w-md flex-col items-center text-center space-y-6">
        <div className="relative flex h-28 w-28 items-center justify-center">
          <svg
            viewBox="0 0 120 120"
            className="h-28 w-28 animate-orbit-slow"
            aria-hidden="true"
          >
            <circle
              cx="60"
              cy="60"
              r="54"
              fill="none"
              stroke="#C2B8A2"
              strokeOpacity="0.25"
              strokeWidth="1.5"
              strokeDasharray="6 6"
            />
            <circle cx="60" cy="6" r="4" fill="#A8441C" />
            <circle cx="114" cy="60" r="3" fill="#F6EBC8" />
          </svg>
          <div className="absolute inset-4 rounded-full border-2 border-t-[#A8441C] border-r-[#F6EBC8] border-b-transparent border-l-transparent animate-spin" />
          <span className="font-mono text-sm font-semibold text-[#F6EBC8]">
            {percent}%
          </span>
        </div>

        <div className="space-y-2">
          <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-[#F0A27C]">
            RepoPilot AI
          </p>
          <h2 className="font-display text-3xl font-normal text-[#FDF9EE]">
            Isolated Engineering Workbench
          </h2>
          <p className="font-mono text-xs text-[#C2B8A2]">
            {BOOT_STEPS[stepIndex]}
          </p>
        </div>

        <div className="h-1.5 w-64 overflow-hidden rounded-full bg-[#3A3631]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-[#A8441C] via-[#BE5327] to-[#F6EBC8] transition-[width] duration-75"
            style={{ width: `${percent}%` }}
          />
        </div>

        <button
          type="button"
          onClick={() => setPhase("hidden")}
          className="font-mono text-[11px] uppercase tracking-widest text-[#C2B8A2] hover:text-[#F6EBC8]"
        >
          Skip Intro
        </button>
      </div>
    </div>
  );
}
