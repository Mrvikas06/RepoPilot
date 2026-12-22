export function BackgroundDecorations() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 hidden overflow-hidden xl:block"
    >
      {/* Left margin global GitHub & achievement emblems */}
      <div className="animate-float-slow absolute top-28 left-6 -rotate-12 opacity-20 text-[#242320]">
        <svg width="72" height="72" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 .5C5.65.5.5 5.65.5 12a11.5 11.5 0 0 0 7.86 10.92c.58.1.79-.25.79-.56v-2.02c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.84 1.19 3.1 0 4.42-2.69 5.39-5.25 5.68.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z" />
        </svg>
      </div>

      {/* Left: Pull Shark / PR Merge Achievement Stamp */}
      <div
        style={{ animationDelay: "1.2s" }}
        className="animate-float-slow absolute top-[46%] left-5 rotate-6 opacity-25"
      >
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-dashed border-[#A8441C] bg-[#FDF9EE]/60 text-[#A8441C]">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <circle cx="6" cy="6" r="2.5" />
            <circle cx="18" cy="18" r="2.5" />
            <circle cx="6" cy="18" r="2.5" />
            <path d="M6 8.5v7M18 15.5V9a3 3 0 0 0-3-3h-3" />
          </svg>
          <span className="mt-0.5 font-mono text-[8px] font-bold uppercase tracking-wider">
            Pull Shark
          </span>
        </div>
      </div>

      {/* Left: Starstruck Achievement Stamp */}
      <div
        style={{ animationDelay: "2.1s" }}
        className="animate-float-slow absolute bottom-28 left-8 -rotate-6 opacity-25"
      >
        <div className="flex h-16 w-16 flex-col items-center justify-center rounded-full border-2 border-[#242320] bg-[#EFE7D6]/70 text-[#242320]">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 2l2.9 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l7.1-1.01L12 2z" />
          </svg>
          <span className="font-mono text-[7px] font-bold uppercase tracking-wider">
            Starstruck
          </span>
        </div>
      </div>

      {/* Right margin global GitHub & achievement emblems */}
      <div
        style={{ animationDelay: "0.8s" }}
        className="animate-float-slow absolute top-32 right-6 rotate-12 opacity-25"
      >
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-[#A8441C] bg-[#FDF9EE]/60 text-[#A8441C]">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M12 3l7 4v5c0 4.5-3 8.2-7 9.5-4-1.3-7-5-7-9.5V7l7-4z" />
            <path d="M9 12l2 2 4-4" />
          </svg>
          <span className="mt-0.5 font-mono text-[8px] font-bold uppercase tracking-wider">
            Verified
          </span>
        </div>
      </div>

      {/* Right: Galaxy Brain / Quickdraw Achievement Stamp */}
      <div
        style={{ animationDelay: "1.6s" }}
        className="animate-float-slow absolute top-[48%] right-5 -rotate-6 opacity-20 text-[#242320]"
      >
        <svg width="68" height="68" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 .5C5.65.5.5 5.65.5 12a11.5 11.5 0 0 0 7.86 10.92c.58.1.79-.25.79-.56v-2.02c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.84 1.19 3.1 0 4.42-2.69 5.39-5.25 5.68.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z" />
        </svg>
      </div>

      {/* Right: Pair Extraordinaire / Trophy Achievement Stamp */}
      <div
        style={{ animationDelay: "2.4s" }}
        className="animate-float-slow absolute bottom-24 right-8 rotate-6 opacity-25"
      >
        <div className="flex h-16 w-16 flex-col items-center justify-center rounded-full border-2 border-dashed border-[#242320] bg-[#EFE7D6]/70 text-[#242320]">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4z" />
            <path d="M7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3" />
          </svg>
          <span className="font-mono text-[7px] font-bold uppercase tracking-wider">
            Pair Pro
          </span>
        </div>
      </div>
    </div>
  );
}
