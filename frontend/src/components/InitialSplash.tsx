"use client";

import { useEffect, useState } from "react";

export function InitialSplash() {
  const [phase, setPhase] = useState<"active" | "exiting" | "hidden">("active");
  const [percent, setPercent] = useState(0);

  useEffect(() => {
    const started = performance.now();
    const duration = 1800;
    let rafId = 0;
    let exitTimer: ReturnType<typeof setTimeout> | undefined;

    const tick = (now: number) => {
      const elapsed = now - started;
      const t = Math.min(1, elapsed / duration);
      // Ease-out cubic progression for natural deceleration
      const eased = 1 - Math.pow(1 - t, 3);
      setPercent(Math.round(eased * 100));

      if (t < 1) {
        rafId = requestAnimationFrame(tick);
      } else {
        setPhase("exiting");
        exitTimer = setTimeout(() => setPhase("hidden"), 450);
      }
    };

    rafId = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(rafId);
      if (exitTimer) clearTimeout(exitTimer);
    };
  }, []);

  if (phase === "hidden") return null;

  return (
    <div
      role="dialog"
      aria-label="RepoPilot AI startup splash"
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center bg-[#F7F1E3] px-6 text-[#242320] transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] ${
        phase === "exiting"
          ? "pointer-events-none -translate-y-6 opacity-0"
          : "opacity-100"
      }`}
    >
      <div className="w-full max-w-sm space-y-6 text-center">
        {/* Monogram & Wordmark */}
        <div className="flex flex-col items-center space-y-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-[14px] border-2 border-[#242320] bg-[#FDF9EE] font-display text-xl font-medium text-[#242320] shadow-[4px_4px_0px_0px_#A8441C]">
            RP
          </div>
          <div className="space-y-1">
            <h2 className="font-display text-3xl font-normal tracking-[-0.02em] text-[#242320]">
              RepoPilot AI
            </h2>
            <p className="text-xs text-[#4B463F]">
              Verified code analysis and human-approved Pull Requests
            </p>
          </div>
        </div>

        {/* Hairline Editorial Progress Rule */}
        <div className="space-y-2.5">
          <div className="h-[3px] w-full overflow-hidden rounded-full bg-[#C2B8A2]/45">
            <div
              className="h-full rounded-full bg-[#A8441C] transition-[width] duration-75"
              style={{ width: `${percent}%` }}
            />
          </div>

          <div className="flex items-center justify-between font-mono text-[11px] text-[#6F685D] tabular-nums">
            <span>Initializing workspace</span>
            <span>{String(percent).padStart(2, "0")}%</span>
          </div>
        </div>

        <div>
          <button
            type="button"
            onClick={() => setPhase("hidden")}
            className="text-xs font-medium text-[#6F685D] underline-offset-4 transition-colors hover:text-[#242320] hover:underline"
          >
            Skip Intro
          </button>
        </div>
      </div>
    </div>
  );
}
