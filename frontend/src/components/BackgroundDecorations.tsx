export function BackgroundDecorations() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 hidden overflow-hidden xl:block"
    >
      {/* LEFT MARGIN: GitHub Octocat */}
      <div className="animate-float-slow absolute top-24 left-6 -rotate-12 opacity-20 text-[#242320]">
        <svg width="64" height="64" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 .5C5.65.5.5 5.65.5 12a11.5 11.5 0 0 0 7.86 10.92c.58.1.79-.25.79-.56v-2.02c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.84 1.19 3.1 0 4.42-2.69 5.39-5.25 5.68.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z" />
        </svg>
      </div>

      {/* LEFT: Pull Shark Achievement */}
      <div
        style={{ animationDelay: "0.9s" }}
        className="animate-float-slow absolute top-[36%] left-5 rotate-6 opacity-25"
      >
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-[#A8441C] bg-[#FDF9EE]/80 text-[#A8441C] shadow-[3px_3px_0px_0px_rgba(36,35,32,0.2)]">
          <svg width="30" height="30" viewBox="0 0 32 32" fill="none">
            <path
              d="M7 21c3-2 6-2 9 0s6 2 9 0"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
            />
            <path
              d="M11 19c1-6 4-10 8-12-1 4-1 8 2 12"
              fill="currentColor"
              fillOpacity="0.25"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinejoin="round"
            />
          </svg>
          <span className="font-mono text-[8px] font-bold uppercase tracking-wider">
            Pull Shark
          </span>
        </div>
      </div>

      {/* LEFT: Quickdraw Achievement */}
      <div
        style={{ animationDelay: "1.8s" }}
        className="animate-float-slow absolute top-[62%] left-7 -rotate-6 opacity-25"
      >
        <div className="flex h-18 w-18 flex-col items-center justify-center rounded-full border-2 border-dashed border-[#242320] bg-[#EFE7D6]/80 p-2 text-[#242320]">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" fill="currentColor" fillOpacity="0.2" />
          </svg>
          <span className="font-mono text-[7px] font-bold uppercase tracking-wider">
            Quickdraw
          </span>
        </div>
      </div>

      {/* LEFT: Starstruck Achievement */}
      <div
        style={{ animationDelay: "2.5s" }}
        className="animate-float-slow absolute bottom-20 left-6 rotate-12 opacity-25"
      >
        <div className="flex h-16 w-16 flex-col items-center justify-center rounded-full border-2 border-[#A8441C] bg-[#FDF9EE]/80 text-[#A8441C]">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 2l2.9 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l7.1-1.01L12 2z" />
          </svg>
          <span className="font-mono text-[7px] font-bold uppercase tracking-wider">
            Starstruck
          </span>
        </div>
      </div>

      {/* RIGHT MARGIN: Galaxy Brain Achievement */}
      <div
        style={{ animationDelay: "0.6s" }}
        className="animate-float-slow absolute top-24 right-6 rotate-6 opacity-25"
      >
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-[#242320] bg-[#FDF9EE]/80 text-[#242320] shadow-[3px_3px_0px_0px_rgba(168,68,28,0.25)]">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
            <circle cx="12" cy="12" r="4" fill="#A8441C" fillOpacity="0.25" />
            <ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(30 12 12)" />
            <ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(-30 12 12)" />
          </svg>
          <span className="mt-0.5 font-mono text-[7px] font-bold uppercase tracking-wider">
            Galaxy Brain
          </span>
        </div>
      </div>

      {/* RIGHT: YOLO Achievement */}
      <div
        style={{ animationDelay: "1.4s" }}
        className="animate-float-slow absolute top-[40%] right-5 -rotate-12 opacity-25"
      >
        <div className="flex h-18 w-18 flex-col items-center justify-center rounded-full border-2 border-dashed border-[#A8441C] bg-[#EFE7D6]/80 p-2 text-[#A8441C]">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z" />
            <path d="m12 15-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z" />
          </svg>
          <span className="font-mono text-[8px] font-bold uppercase tracking-wider">
            YOLO
          </span>
        </div>
      </div>

      {/* RIGHT: Arctic Code Vault Contributor */}
      <div
        style={{ animationDelay: "2.0s" }}
        className="animate-float-slow absolute top-[65%] right-6 rotate-6 opacity-25"
      >
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-[#242320] bg-[#FDF9EE]/80 text-[#242320]">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M12 2v20M2 12h20M4.93 4.93l14.14 14.14M19.07 4.93L4.93 19.07" />
          </svg>
          <span className="mt-0.5 font-mono text-[7px] font-bold uppercase tracking-wider">
            Code Vault
          </span>
        </div>
      </div>

      {/* RIGHT: Pair Extraordinaire */}
      <div
        style={{ animationDelay: "2.7s" }}
        className="animate-float-slow absolute bottom-20 right-7 -rotate-6 opacity-25"
      >
        <div className="flex h-16 w-16 flex-col items-center justify-center rounded-full border-2 border-[#A8441C] bg-[#EFE7D6]/80 text-[#A8441C]">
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
