"use client";

import { useEffect, useState } from "react";

export function InitialSplash() {
  const [phase, setPhase] = useState<"active" | "exiting" | "hidden">("active");
  const [percent, setPercent] = useState(0);

  useEffect(() => {
    if (
      typeof window !== "undefined" &&
      new URLSearchParams(window.location.search).get("nosplash") === "1"
    ) {
      setPhase("hidden");
      return;
    }

    const started = performance.now();
    const duration = 2000;
    let rafId = 0;
    let exitTimer: ReturnType<typeof setTimeout> | undefined;

    const tick = (now: number) => {
      const elapsed = now - started;
      const t = Math.min(1, elapsed / duration);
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
      <div className="w-full max-w-2xl space-y-8 text-center">
        <div className="flex flex-col items-center space-y-5">
          <div className="flex h-16 w-16 items-center justify-center rounded-[16px] border-2 border-[#242320] bg-[#FDF9EE] font-display text-2xl font-medium text-[#242320] shadow-[6px_6px_0px_0px_#A8441C]">
            RP
          </div>
          <div className="space-y-3">
            <h2 className="font-display text-5xl sm:text-7xl font-normal leading-[1.02] tracking-[-0.025em] text-[#242320]">
              RepoPilot <span className="italic text-[#A8441C]">AI</span>
            </h2>
            <p className="mx-auto max-w-md text-base leading-[1.6] text-[#4B463F]">
              Isolated defect analysis, sandbox verification, and human-approved Pull
              Requests.
            </p>
          </div>
        </div>

        <div className="mx-auto w-full max-w-md space-y-3">
          <div className="h-1 w-full overflow-hidden rounded-full bg-[#C2B8A2]/50">
            <div
              className="h-full rounded-full bg-[#A8441C] transition-[width] duration-75"
              style={{ width: `${percent}%` }}
            />
          </div>

          <div className="flex items-center justify-between font-mono text-xs uppercase tracking-[0.12em] text-[#6F685D] tabular-nums">
            <span>Preparing workspace</span>
            <span>{String(percent).padStart(2, "0")}%</span>
          </div>
        </div>

        <div>
          <button
            type="button"
            onClick={() => setPhase("hidden")}
            className="rounded-full border border-[#C2B8A2] bg-[#FDF9EE] px-4 py-1.5 text-xs font-medium text-[#4B463F] transition hover:-translate-y-0.5 hover:border-[#242320] hover:text-[#242320]"
          >
            Skip Intro
          </button>
        </div>
      </div>
    </div>
  );
}
