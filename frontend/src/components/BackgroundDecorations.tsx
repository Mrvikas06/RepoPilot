"use client";

import { useEffect, useState, type CSSProperties } from "react";

type EmblemKind =
  | "octocat"
  | "pull_shark"
  | "quickdraw"
  | "starstruck"
  | "galaxy_brain"
  | "yolo"
  | "code_vault"
  | "pair_pro";

interface FloatingEmblem {
  id: string;
  kind: EmblemKind;
  side: "left" | "right";
  topPct: number;
  offsetPx: number;
  durationSec: number;
  delaySec: number;
  dx1: number;
  dy1: number;
  dx2: number;
  dy2: number;
  rotA: number;
  rotB: number;
  rotC: number;
  scale: number;
}

const EMBLEM_POOL: EmblemKind[] = [
  "octocat",
  "pull_shark",
  "quickdraw",
  "starstruck",
  "galaxy_brain",
  "yolo",
  "code_vault",
  "pair_pro",
];

function rand(min: number, max: number): number {
  return min + Math.random() * (max - min);
}

function buildRandomizedEmblems(): FloatingEmblem[] {
  const items: FloatingEmblem[] = [];
  const total = 12;
  for (let i = 0; i < total; i += 1) {
    const side = i % 2 === 0 ? "left" : "right";
    const kind: EmblemKind =
      i < 2
        ? "octocat"
        : EMBLEM_POOL[Math.floor(Math.random() * EMBLEM_POOL.length)];
    items.push({
      id: `emblem-${i}-${kind}`,
      kind,
      side,
      topPct: 8 + Math.floor(i / 2) * 15 + rand(-3, 3),
      offsetPx: Math.round(rand(14, 46)),
      durationSec: Number(rand(9, 17).toFixed(1)),
      delaySec: Number(rand(-8, 0).toFixed(1)),
      dx1: Math.round(rand(-18, 22)),
      dy1: Math.round(rand(-28, 24)),
      dx2: Math.round(rand(-22, 18)),
      dy2: Math.round(rand(-20, 28)),
      rotA: Math.round(rand(-14, 14)),
      rotB: Math.round(rand(-16, 16)),
      rotC: Math.round(rand(-12, 12)),
      scale: Number(rand(0.85, 1.15).toFixed(2)),
    });
  }
  return items;
}

function EmblemGraphic({ kind }: { kind: EmblemKind }) {
  switch (kind) {
    case "octocat":
      return (
        <div className="text-[#242320] opacity-25">
          <svg width="62" height="62" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 .5C5.65.5.5 5.65.5 12a11.5 11.5 0 0 0 7.86 10.92c.58.1.79-.25.79-.56v-2.02c-3.2.7-3.87-1.36-3.87-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.1-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.81 1.19 1.84 1.19 3.1 0 4.42-2.69 5.39-5.25 5.68.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5Z" />
          </svg>
        </div>
      );
    case "pull_shark":
      return (
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-[#A8441C] bg-[#FDF9EE]/80 text-[#A8441C] opacity-30 shadow-[3px_3px_0px_0px_rgba(36,35,32,0.2)]">
          <svg width="28" height="28" viewBox="0 0 32 32" fill="none">
            <path d="M7 21c3-2 6-2 9 0s6 2 9 0" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            <path d="M11 19c1-6 4-10 8-12-1 4-1 8 2 12" fill="currentColor" fillOpacity="0.25" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
          </svg>
          <span className="font-mono text-[8px] font-bold uppercase tracking-wider">Pull Shark</span>
        </div>
      );
    case "quickdraw":
      return (
        <div className="flex h-18 w-18 flex-col items-center justify-center rounded-full border-2 border-dashed border-[#242320] bg-[#EFE7D6]/85 p-2 text-[#242320] opacity-30">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" fill="currentColor" fillOpacity="0.2" />
          </svg>
          <span className="font-mono text-[7px] font-bold uppercase tracking-wider">Quickdraw</span>
        </div>
      );
    case "starstruck":
      return (
        <div className="flex h-16 w-16 flex-col items-center justify-center rounded-full border-2 border-[#A8441C] bg-[#FDF9EE]/80 text-[#A8441C] opacity-30">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 2l2.9 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l7.1-1.01L12 2z" />
          </svg>
          <span className="font-mono text-[7px] font-bold uppercase tracking-wider">Starstruck</span>
        </div>
      );
    case "galaxy_brain":
      return (
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-[#242320] bg-[#FDF9EE]/80 text-[#242320] opacity-30 shadow-[3px_3px_0px_0px_rgba(168,68,28,0.25)]">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7">
            <circle cx="12" cy="12" r="4" fill="#A8441C" fillOpacity="0.25" />
            <ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(30 12 12)" />
            <ellipse cx="12" cy="12" rx="10" ry="4.5" transform="rotate(-30 12 12)" />
          </svg>
          <span className="mt-0.5 font-mono text-[7px] font-bold uppercase tracking-wider">Galaxy Brain</span>
        </div>
      );
    case "yolo":
      return (
        <div className="flex h-18 w-18 flex-col items-center justify-center rounded-full border-2 border-dashed border-[#A8441C] bg-[#EFE7D6]/85 p-2 text-[#A8441C] opacity-30">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z" />
            <path d="m12 15-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z" />
          </svg>
          <span className="font-mono text-[8px] font-bold uppercase tracking-wider">YOLO</span>
        </div>
      );
    case "code_vault":
      return (
        <div className="flex h-20 w-20 flex-col items-center justify-center rounded-full border-2 border-[#242320] bg-[#FDF9EE]/80 text-[#242320] opacity-30">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M12 2v20M2 12h20M4.93 4.93l14.14 14.14M19.07 4.93L4.93 19.07" />
          </svg>
          <span className="mt-0.5 font-mono text-[7px] font-bold uppercase tracking-wider">Code Vault</span>
        </div>
      );
    case "pair_pro":
      return (
        <div className="flex h-16 w-16 flex-col items-center justify-center rounded-full border-2 border-[#A8441C] bg-[#EFE7D6]/85 text-[#A8441C] opacity-30">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4z" />
            <path d="M7 6H4v2a3 3 0 0 0 3 3M17 6h3v2a3 3 0 0 1-3 3" />
          </svg>
          <span className="font-mono text-[7px] font-bold uppercase tracking-wider">Pair Pro</span>
        </div>
      );
  }
}

export function BackgroundDecorations() {
  const [emblems, setEmblems] = useState<FloatingEmblem[]>([]);

  useEffect(() => {
    setEmblems(buildRandomizedEmblems());
  }, []);

  if (emblems.length === 0) return null;

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 hidden overflow-hidden xl:block"
    >
      {emblems.map((item) => {
        const style = {
          top: `${item.topPct}%`,
          [item.side]: `${item.offsetPx}px`,
          "--dur": `${item.durationSec}s`,
          "--dx1": `${item.dx1}px`,
          "--dy1": `${item.dy1}px`,
          "--dx2": `${item.dx2}px`,
          "--dy2": `${item.dy2}px`,
          "--rot-a": `${item.rotA}deg`,
          "--rot-b": `${item.rotB}deg`,
          "--rot-c": `${item.rotC}deg`,
          animationDelay: `${item.delaySec}s`,
        } as CSSProperties;

        return (
          <div key={item.id} style={style} className="animate-drift absolute">
            <div style={{ transform: `scale(${item.scale})` }}>
              <EmblemGraphic kind={item.kind} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
