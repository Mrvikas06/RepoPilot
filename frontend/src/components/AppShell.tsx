"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { ScrollProgressBar } from "@/components/MotionPrimitives";
import { InitialSplash } from "@/components/InitialSplash";
import { BackgroundDecorations } from "@/components/BackgroundDecorations";
import { Navbar } from "@/components/Navbar";

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="relative min-h-screen flex flex-col">
      <InitialSplash />
      <ScrollProgressBar />
      <BackgroundDecorations />
      <Navbar />
      <main className="relative z-10 mx-auto w-full max-w-[1480px] flex-1 px-6 lg:px-10 py-8">
        {children}
      </main>
      <footer className="relative z-10 border-t border-[var(--border-subtle)] bg-[#242320] text-[#F7F1E3]">
        <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-4 px-6 lg:px-10 py-7 text-xs">
          <div className="space-y-1">
            <span className="font-display text-base text-[#F6EBC8]">RepoPilot AI</span>
            <p className="text-[#C2B8A2]">
              Untrusted repo isolation · Hash-bound human approval
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4 text-[#F6EBC8]">
            <Link href="/architecture" className="hover:text-[#F0A27C] transition-colors">
              Architecture
            </Link>
            <Link href="/security" className="hover:text-[#F0A27C] transition-colors">
              Security
            </Link>
            <Link href="/benchmarks" className="hover:text-[#F0A27C] transition-colors">
              Benchmarks
            </Link>
            <Link href="/runs" className="hover:text-[#F0A27C] transition-colors">
              Runs
            </Link>
            <Link href="/repos" className="hover:text-[#F0A27C] transition-colors">
              Repositories
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
